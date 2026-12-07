#!/usr/bin/env python3
"""Helpers for scripts/tools/push_clean.sh (standard library only; see docs/PUSH.md).

Sub-commands
  msgfilter                       stdin -> stdout: drop Claude attribution lines from a commit message
  scan   --git-dir D --base B --tip T --out FILE [--redact-list F] [--allow-list F]
                                  safety scan of every object the range B..T introduces (exit 0 clean, 2 blocker, 4 refused)
  redact-prepare --git-dir D --out FILE [--redact-list F]
                                  write the redacted copy of every listed blob into D, plus the old -> new blob map FILE
  indexfilter --map FILE          git filter-branch --index-filter helper: swap the listed blobs for their redacted copies
  verify --git-dir D --base B --old-tip T --new-tip N --map FILE [--prev-map FILE ...] [--redact-list F]
                                  compare the original range with the rewritten one, scan the REWRITTEN range for owner addresses,
                                  write the id map (exit 0 ok, 3 failure, 4 refused)

Credentials are never printed in full: file, line and the first 6 characters only. E-mail addresses are printed masked, the owner's
address is never printed at all (every line that leaves this program is scrubbed). Everything fails closed: a missing or unusable
owner list or tracked list refuses (exit 4).
"""
import argparse
import collections
import hashlib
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


class BatchCheck:
    """one persistent cat-file --batch-check: object id of '<tree>:<path>' or None."""

    def __init__(self, gitdir):
        self.p = subprocess.Popen(["git", "--git-dir", gitdir, "cat-file", "--batch-check"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def sha(self, spec):
        self.p.stdin.write(spec.encode("utf-8") + b"\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline().split()
        if not line:
            raise SystemExit("cat-file --batch-check gave no answer")
        return None if line[-1] == b"missing" else line[0].decode()

    def close(self):
        self.p.stdin.close()
        self.p.wait()


# raw diff entry as printed by `git log/diff-tree --raw -z --no-abbrev`: ':<old mode> <new mode> <old id> <new id> <status>' NUL path NUL
RAW_ENTRY = re.compile(rb"^:[0-7]{6} [0-7]{6} [0-9a-f]{40} [0-9a-f]{40} [A-Z][0-9]*$")


def raw_entries(out: bytes):
    """yield (old mode, new mode, old id, new id, status, path bytes) from a `--raw -z` output."""
    toks = out.split(b"\0")
    i = 0
    while i < len(toks):
        t = toks[i]
        if RAW_ENTRY.match(t) and i + 1 < len(toks):
            f = t.split(b" ")
            yield f[0][1:].decode(), f[1].decode(), f[2].decode(), f[3].decode(), f[4].decode(), toks[i + 1]
            i += 2
        else:
            i += 1


class Occurrences:
    """Every (path, blob) pair the commits of BASE..TIP introduce (the added and changed entries of git log --raw), so that a blob
    that sits under several names is judged at ALL of them, not only at the first one `rev-list --objects` happens to print."""

    def __init__(self, gd, base, tip):
        out = git(gd, "log", "-m", "--no-renames", "--raw", "-r", "-z", "--no-abbrev", "--format=", "%s..%s" % (base, tip))
        self.by_blob = collections.defaultdict(set)
        self.names = set()          # raw path bytes of every entry the range touches (the path-name check)
        for _om, _nm, _oid, nid, st, path in raw_entries(out):
            self.names.add(path)
            if st[:1] != "D":
                self.by_blob[nid].add(path.decode("utf-8", "replace"))

    def paths(self, blob):
        return sorted(self.by_blob.get(blob, ()))


# ----------------------------------------------------------------------------------------------------------------------
# owner addresses, redaction list, pinned allow list, reserved test domains (docs/PUSH.md)
# ----------------------------------------------------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REDACT_LIST = os.path.join(HERE, "push_clean_redact.tsv")
DEFAULT_ALLOW_LIST = os.path.join(HERE, "push_clean_allow.tsv")
OWNER_ENV = "PUSH_CLEAN_OWNER_EMAILS"
OWNER_FILE = "~/.config/pushclean/owner_emails"
EXIT_BLOCKERS, EXIT_VERIFY, EXIT_REFUSED = 2, 3, 4
REDACTED = b"REDACTED"
REDACT_HEADER = ("blob", "path", "reason")
ALLOW_HEADER = ("kind", "sha256", "path", "reason", "date")
ADDR_ITEM = re.compile(r"^[^@\s,;]+@[^@\s,;]+$")


class Refused(Exception):
    """The tool cannot run safely (no owner address, a tracked list missing or unusable): it refuses, fail closed."""


def load_owner_emails():
    """Owner addresses as lower-case bytes. Only from the environment variable PUSH_CLEAN_OWNER_EMAILS (comma separated) when it
    is set, otherwise from the file ~/.config/pushclean/owner_emails (one address per line). There is no default in the source.
    Fewer than one address is a refusal, never a pass."""
    env = os.environ.get(OWNER_ENV)
    if env is not None:
        items, where = env.replace("\n", ",").split(","), "the environment variable %s" % OWNER_ENV
    else:
        where = "the file %s" % OWNER_FILE
        try:
            with open(os.path.expanduser(OWNER_FILE), "r", encoding="utf-8") as fh:
                items = fh.read().splitlines()
        except (OSError, UnicodeDecodeError) as e:
            raise Refused("no owner e-mail address is configured: %s is not set and %s cannot be read (%s); put the owner's address(es) "
                          "into %s (one per line, mode 600, outside any repository) or set %s" % (OWNER_ENV, OWNER_FILE, type(e).__name__, OWNER_FILE, OWNER_ENV))
    out = []
    for n, it in enumerate(items, 1):
        it = it.strip()
        if not it or it.startswith("#"):
            continue
        if not ADDR_ITEM.match(it):
            raise Refused("entry %d of the owner e-mail address list in %s is not an e-mail address" % (n, where))
        out.append(it.lower().encode())
    if not out:
        raise Refused("no owner e-mail address is configured: %s holds no address (the scan cannot tell which address is private "
                      "without it)" % where)
    return sorted(set(out))


def owner_regex(owners):
    """bytes, case-insensitive; longest address first so that one address never hides inside another."""
    return re.compile(b"|".join(re.escape(o) for o in sorted(set(owners), key=lambda x: (-len(x), x))), re.I)


def has_owner(data: bytes, rx) -> bool:
    return b"@" in data and rx.search(data) is not None      # every owner address holds an '@': memchr first, regex only if needed


def redact_bytes(data: bytes, rx) -> bytes:
    """the one and only redaction: every occurrence of an owner address becomes the literal REDACTED."""
    return rx.sub(REDACTED, data)


def make_scrub(rx):
    """no line that leaves this program may carry an owner address (a path name could)."""
    def scrub(s):
        return rx.sub(b"[owner address]", s.encode("utf-8", "replace")).decode("utf-8", "replace")
    return scrub


def read_tsv(path, header, what):
    """rows of a tracked tab-separated list: blank lines and '#' lines ignored, the header row is required, anything malformed refuses."""
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise Refused("cannot read the %s %s (%s)" % (what, path, type(e).__name__))
    rows, seen_header = [], False
    for n, line in enumerate(text.split("\n"), 1):
        line = line.rstrip("\r")
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("\t")
        if not seen_header:
            if f != list(header):
                raise Refused("%s %s line %d: the first row must be the header %s" % (what, path, n, " <TAB> ".join(header)))
            seen_header = True
            continue
        if len(f) != len(header) or any(not x.strip() for x in f):
            raise Refused("%s %s line %d: expected %d non-empty tab-separated fields" % (what, path, n, len(header)))
        rows.append((n, f))
    if not seen_header:
        raise Refused("%s %s has no header row" % (what, path))
    return rows


def load_redact_list(path):
    """{(blob id, path): reason}"""
    out = {}
    for n, (blob, p, reason) in read_tsv(path, REDACT_HEADER, "redaction list"):
        if not re.fullmatch(r"[0-9a-f]{40}", blob):
            raise Refused("redaction list %s line %d: the blob column is not a full blob id (40 lower-case hex digits)" % (path, n))
        out[(blob, p)] = reason
    return out


class AllowList:
    """Pinned exceptions: (kind, sha256 of the exact token, path). An entry allows that token at that path and nothing else."""

    def __init__(self, rows):
        self.rows = frozenset(rows)

    def allowed(self, kind, token: bytes, path: str) -> bool:
        if kind == "email":
            token = token.lower()
        return (kind, hashlib.sha256(token).hexdigest(), path) in self.rows


def load_allow_list(path):
    rows = set()
    for n, (kind, sha, p, _reason, date) in read_tsv(path, ALLOW_HEADER, "allow list"):
        if kind not in ("email", "credential"):
            raise Refused("allow list %s line %d: the kind must be email or credential" % (path, n))
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise Refused("allow list %s line %d: the sha256 column is not 64 lower-case hex digits (the file holds hashes, never a token)" % (path, n))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise Refused("allow list %s line %d: the date column is not YYYY-MM-DD" % (path, n))
        rows.add((kind, sha, p))
    return AllowList(rows)


# domains reserved for documentation and testing (RFC 2606 / 6761): the name itself and every sub-domain; the top-level names; localhost
RESERVED_DOMAINS = ("example.com", "example.org", "example.net")
RESERVED_TLDS = ("example", "test", "invalid", "localhost")


def reserved_domain(domain: str) -> bool:
    d = domain.lower().rstrip(".")
    return (any(d == r or d.endswith("." + r) for r in RESERVED_DOMAINS)
            or any(d == t or d.endswith("." + t) for t in RESERVED_TLDS))


def owner_parts_of_commit(raw: bytes, rx):
    """which parts of a raw commit object hold an owner address: author, committer, message, any other header."""
    if not has_owner(raw, rx):
        return []
    hdr, msg = parse_commit(raw)
    parts = []
    for k, vals in hdr.items():
        if any(has_owner(v, rx) for v in vals):
            parts.append(k.decode("latin1") if k in (b"author", b"committer") else "header '%s'" % k.decode("latin1"))
    if has_owner(msg, rx):
        parts.append("message")
    return parts or ["commit object"]


def owner_scan_range(gd, base, tip, rx):
    """The check on what a push would publish, run on the REWRITTEN range in the clone: every blob BASE..TIP introduces (binary ones
    too), every commit object (author, committer, message, other headers), every path name. Returns findings; none holds an address."""
    found = []
    first = {}
    for l in git(gd, "rev-list", "--objects", "%s..%s" % (base, tip)).decode("utf-8", "replace").splitlines():
        s, _, p = l.partition(" ")
        first.setdefault(s, p)
    types = git(gd, "cat-file", "--batch-check=%(objecttype) %(objectname)", inp="\n".join(first).encode()).decode().splitlines()
    blobs = [t.split()[1] for t in types if t.startswith("blob ")]
    for sha, _, data in batch_read(gd, blobs):
        if has_owner(data, rx):
            found.append("blob %s at %s" % (sha[:10], first[sha]))
    commits = git(gd, "rev-list", "%s..%s" % (base, tip)).decode().split()
    for sha, _, raw in batch_read(gd, commits):
        for part in owner_parts_of_commit(raw, rx):
            found.append("%s of commit %s" % (part, sha[:8]))
    names = Occurrences(gd, base, tip).names
    for name in sorted(names):
        if has_owner(name, rx):
            found.append("path name %s" % name.decode("utf-8", "replace"))
    return found, len(blobs), len(commits), len(names)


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
EMAIL = re.compile(rb"[A-Za-z0-9._%+\-]+@(?:[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}|localhost\b)")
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
    s = b.decode("latin1")
    if "@" not in s:
        return s[:2] + "***"
    u, d = s.split("@", 1)
    return u[:2] + "***@" + d


def cmd_scan(a):
    gd, base, tip = a.git_dir, a.base, a.tip
    try:
        owners = load_owner_emails()
        redact = load_redact_list(a.redact_list)
        allow = load_allow_list(a.allow_list)
    except Refused as e:
        print("scan: REFUSED: %s" % e, file=sys.stderr)
        return EXIT_REFUSED
    owner_rx = owner_regex(owners)
    scrub = make_scrub(owner_rx)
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
    commits = git(gd, "rev-list", "%s..%s" % (base, tip)).decode().split()
    info.append("range %s..%s: %d commits, %d blobs (%.1f MB uncompressed)" % (base[:8], tip[:8], len(commits), len(blobs), sum(s for _, s in blobs) / 1e6))
    occ = Occurrences(gd, base, tip)      # every (path, blob) pair of the range: pins are judged at ALL paths of a blob

    def pinned(kind, token, where):
        """allowed only if EVERY path in `where` has a pinned entry for exactly this token."""
        return bool(where) and all(allow.allowed(kind, token, p) for p in where)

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
    emails = collections.defaultdict(dict)        # token -> {blob id: first path}
    ips = collections.defaultdict(collections.Counter)
    homes = collections.defaultdict(collections.Counter)
    accts = collections.defaultdict(collections.Counter)
    phones = collections.defaultdict(collections.Counter)
    owner_blobs = {}                              # blob id -> number of owner-address matches
    nweak = 0
    for sha, typ, data in batch_read(gd, [s for s, _ in blobs]):
        path = paths[sha][0]
        if has_owner(data, owner_rx):             # first and for every blob, binary ones too
            owner_blobs[sha] = len(owner_rx.findall(data))
        binary = b"\0" in data[:8000]
        for name, rx in STRONG.items():
            if binary and name in ("bearer_token", "cookie_header"):
                continue
            for m in rx.finditer(data):
                val = m.group(0)
                ln = data.count(b"\n", 0, m.start()) + 1
                if name == "openai_or_anthropic_sk" and PLACEHOLDER_STRICT.search(val):
                    warns.append("fake-looking key (test fixture?): %s:%d %s" % (path, ln, mask(val)))
                elif pinned("credential", val, occ.paths(sha)):
                    info.append("credential [%s] allowed by a pinned entry of the allow list: %s:%d (sha256 %s...)" % (name, path, ln, hashlib.sha256(val).hexdigest()[:12]))
                else:
                    blockers.append("possible credential [%s]: %s:%d first 6 chars %r" % (name, path, ln, val[:6].decode("latin1")))
        if binary:
            continue
        for m in GENERIC_QUOTED.finditer(data):
            val = m.group(2)
            ln = data.count(b"\n", 0, m.start()) + 1
            if PLACEHOLDER.search(val) or entropy(val) < 3.0:
                nweak += 1
            elif pinned("credential", val, occ.paths(sha)):
                info.append("literal secret-like assignment allowed by a pinned entry of the allow list: %s:%d (sha256 %s...)" % (path, ln, hashlib.sha256(val).hexdigest()[:12]))
            else:
                blockers.append("literal secret-like assignment: %s:%d name=%s value first 6 chars %r" % (path, ln, m.group(1).decode("latin1"), val[:6].decode("latin1")))
        for m in GENERIC_BARE.finditer(data):
            val = m.group(2)
            if not PLACEHOLDER.search(val) and entropy(val) >= 3.5 and not re.search(rb"[(/.]", val):
                ln = data.count(b"\n", 0, m.start()) + 1
                warns.append("unquoted secret-like assignment: %s:%d name=%s value first 6 chars %r" % (path, ln, m.group(1).decode("latin1"), val[:6].decode("latin1")))
        for m in EMAIL.finditer(data):
            emails[m.group(0)][sha] = path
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

    # the owner's address: never published, never allowed; only a blob on the redaction list may hold it (it is redacted in the copy)
    to_redact = []
    for sha in sorted(owner_blobs):
        where = occ.paths(sha) or [paths[sha][0]]
        unlisted = [p for p in where if (sha, p) not in redact]
        if unlisted:
            blockers.append("owner e-mail address in blob %s at %s (%d match(es)); the blob is not on the redaction list for that path" % (sha[:10], ", ".join(sorted(unlisted)[:3]), owner_blobs[sha]))
        else:
            to_redact.append(sha)
            info.append("owner e-mail address in the listed blob %s at %s (%d match(es)): the public copy holds REDACTED in its place" % (sha[:10], ", ".join(where[:3]), owner_blobs[sha]))
    present = set(b for b, _ in redact) & set(s for s, _ in blobs)
    info.append("redaction list: %d entries, %d of their blobs are in this range, %d of them hold an owner address" % (len(redact), len(present), len(to_redact)))

    for em, where_blobs in emails.items():
        if owner_rx.search(em):
            continue                              # judged above: an owner address is a blocker unless its blob is on the redaction list
        low = em.lower()
        if OK_EMAIL.search(low) or allow_email_re.search(low):
            continue
        shown = sorted(set(where_blobs.values()))
        if reserved_domain(low.rsplit(b"@", 1)[1].decode("latin1")):
            info.append("reserved-domain e-mail address (documentation / test domain, not a blocker): %s (%s)" % (mask_email(em), ", ".join(shown[:2])))
            continue
        all_paths = sorted(set(p for s, first in where_blobs.items() for p in (occ.paths(s) or [first])))
        real_paths = [p for p in all_paths if not VENDOR_PATH.search(p)]
        if not real_paths:
            info.append("third-party e-mail in vendor/licence file: %s (%s)" % (mask_email(em), ", ".join(shown[:2])))
        elif pinned("email", low, real_paths):
            info.append("e-mail address %s allowed by a pinned entry of the allow list: %s" % (mask_email(em), ", ".join(real_paths[:3])))
        else:
            blockers.append("e-mail address %s outside vendor/licence paths: %s (pin it in scripts/tools/push_clean_allow.tsv)" % (mask_email(em), ", ".join(real_paths[:3])))

    # commit metadata and messages
    fmt = "%H%x09%an%x09%ae%x09%cn%x09%ce"
    for l in git(gd, "log", "--format=" + fmt, "%s..%s" % (base, tip)).decode("utf-8", "replace").splitlines():
        h, an, ae, cn, ce = l.split("\t")
        for e in (ae, ce):
            if not re.search(r"@users\.noreply\.github\.com$", e):
                blockers.append("commit %s uses a non-noreply identity: %s" % (h[:8], mask_email(e.encode())))
    for sha, _, raw in batch_read(gd, commits):
        for part in owner_parts_of_commit(raw, owner_rx):
            blockers.append("owner e-mail address in the %s of commit %s" % (part, sha[:8]))
    for name in sorted(occ.names):
        if has_owner(name, owner_rx):
            blockers.append("owner e-mail address in a path name the range introduces: %s" % name.decode("utf-8", "replace"))
    msgs = git(gd, "log", "--format=%B", "%s..%s" % (base, tip))
    for name, rx in STRONG.items():
        for m in rx.finditer(msgs):
            blockers.append("possible credential in a commit message [%s] first 6 chars %r" % (name, m.group(0)[:6].decode("latin1")))
    for em in sorted(set(EMAIL.findall(msgs))):
        low = em.lower()
        if OK_EMAIL.search(low):
            continue
        if reserved_domain(low.rsplit(b"@", 1)[1].decode("latin1")) and not owner_rx.search(low):
            info.append("reserved-domain e-mail address in a commit message (not a blocker): %s" % mask_email(em))
            continue
        blockers.append("e-mail address in a commit message: %s" % mask_email(em))

    # non-blocking inventory, with "already public in the base tree?" for each distinct string
    def present_in_base(s: str) -> str:
        r = subprocess.run(["git", "--git-dir", gd, "grep", "-q", "-I", "-F", "--", s, base], capture_output=True)
        return "already in %s tree" % base[:8] if r.returncode == 0 else "NOT in base tree (new)"

    inv = []
    for title, d in (("ip addresses", ips), ("home directories", homes), ("cluster account paths", accts), ("phone numbers", phones)):
        for k, c in sorted(d.items(), key=lambda kv: -sum(kv[1].values())):
            where = ", ".join("%s(%d)" % (p, n) for p, n in c.most_common(2))
            inv.append("%s: %s  x%d in %d files; %s; e.g. %s" % (title, k if title != "phone numbers" else k, sum(c.values()), len(c),
                                                                  present_in_base(k) if title != "phone numbers" else "n/a", where))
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
    with open(a.out, "w") as fh:
        fh.write(scrub("\n".join(out)) + "\n")
    print("scan: %d blockers, %d warnings, %d blob(s) to redact; report %s" % (len(blockers), len(warns), len(to_redact), a.out))
    for b in blockers[:20]:
        print(scrub("  BLOCKER: " + b))
    return EXIT_BLOCKERS if blockers else 0


# ----------------------------------------------------------------------------------------------------------------------
# redaction (runs in the fresh clone only)
# ----------------------------------------------------------------------------------------------------------------------
def cmd_redact_prepare(a):
    """Write the redacted copy of each listed blob into the clone's object store and record old -> new (per listed path)."""
    try:
        owners = load_owner_emails()
        redact = load_redact_list(a.redact_list)
    except Refused as e:
        print("redact-prepare: REFUSED: %s" % e, file=sys.stderr)
        return EXIT_REFUSED
    rx = owner_regex(owners)
    gd = a.git_dir
    lines, present, changed = [], 0, 0
    for blob in sorted(set(b for b, _ in redact)):
        r = subprocess.run(["git", "--git-dir", gd, "cat-file", "blob", blob], capture_output=True)
        if r.returncode:
            continue                                # a listed blob that is not in this repository: nothing to do
        present += 1
        new = redact_bytes(r.stdout, rx)
        if new == r.stdout:
            newid = blob
        else:
            newid = git(gd, "hash-object", "-w", "--stdin", inp=new).decode().strip()
            changed += 1
        lines += ["%s\t%s\t%s\n" % (blob, newid, p) for (b, p) in sorted(redact) if b == blob]
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write("old_blob\tnew_blob\tpath\n" + "".join(lines))
    print("redact-prepare: %d listed blob(s), %d present in this repository, %d changed by the redaction; map %s" % (len(set(b for b, _ in redact)), present, changed, a.out))
    return 0


def cmd_indexfilter(a):
    """git filter-branch --index-filter: in the temporary index swap each listed (blob, path) for its redacted copy, nothing else."""
    m = {}
    with open(a.map, encoding="utf-8") as fh:
        for n, l in enumerate(fh):
            f = l.rstrip("\n").split("\t")
            if n == 0:
                if f != ["old_blob", "new_blob", "path"]:
                    raise SystemExit("redaction map %s: bad header" % a.map)
                continue
            if len(f) != 3 or not re.fullmatch(r"[0-9a-f]{40}", f[0]) or not re.fullmatch(r"[0-9a-f]{40}", f[1]):
                raise SystemExit("redaction map %s: bad line %d" % (a.map, n + 1))
            m[(f[0], f[2])] = f[1]
    todo = {k: v for k, v in m.items() if k[0] != v}
    if not todo:
        return 0
    wanted = sorted(set(p for _, p in todo))
    r = subprocess.run(["git", "--literal-pathspecs", "ls-files", "-s", "-z", "--"] + wanted, capture_output=True)
    if r.returncode:
        raise SystemExit("git ls-files failed: %s" % r.stderr.decode(errors="replace")[:300])
    upd = []
    for rec in r.stdout.split(b"\0"):
        if not rec:
            continue
        meta, _, path = rec.partition(b"\t")
        mode, blob, stage = meta.decode().split(" ")
        key = (blob, path.decode("utf-8", "replace"))
        if stage == "0" and key in todo:
            upd.append(("%s %s\t" % (mode, todo[key])).encode() + path + b"\0")
    if upd:
        r = subprocess.run(["git", "update-index", "-z", "--index-info"], input=b"".join(upd), capture_output=True)
        if r.returncode:
            raise SystemExit("git update-index failed: %s" % r.stderr.decode(errors="replace")[:300])
    return 0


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


class Redactions:
    """What the redaction list may have changed between a local tree and its public copy, computed here from the local blobs and
    compared byte for byte with what the clone actually holds."""

    def __init__(self, gd, redact, rx):
        self.gd, self.redact, self.rx = gd, redact, rx
        self.paths = sorted(set(p for _, p in redact))
        self.bc = BatchCheck(gd)
        self._blob = {}
        self._pair = {}

    def blob(self, sha):
        if sha not in self._blob:
            self._blob[sha] = git(self.gd, "cat-file", "blob", sha)
        return self._blob[sha]

    def expected(self, sha):
        return redact_bytes(self.blob(sha), self.rx)

    def tree_pair(self, otree, ntree):
        """(list of problems, number of redacted entries) for a local tree and its public copy."""
        key = (otree, ntree)
        if key in self._pair:
            return self._pair[key]
        problems, nred = [], 0
        # (a) every difference must be a listed (blob, path) whose public blob is exactly the redaction of the local one
        if otree != ntree:
            out = git(self.gd, "diff-tree", "-r", "-z", "--raw", "--no-renames", "--no-abbrev", otree, ntree)
            for om, nm, oid, nid, st, path in raw_entries(out):
                p = path.decode("utf-8", "replace")
                if st == "M" and om == nm and (oid, p) in self.redact and self.blob(nid) == self.expected(oid):
                    nred += 1
                else:
                    problems.append("public tree differs from the local tree at %s and that is not a redaction of a listed blob" % p)
        # (b) a listed (blob, path) that the local tree holds must be the redacted copy in the public tree
        for p in self.paths:
            oid = self.bc.sha("%s:%s" % (otree, p))
            if oid is not None and (oid, p) in self.redact:
                nid = self.bc.sha("%s:%s" % (ntree, p))
                if nid is None or self.blob(nid) != self.expected(oid):
                    problems.append("the listed blob at %s is not redacted in the public tree" % p)
        self._pair[key] = (problems, nred)
        return self._pair[key]

    def close(self):
        self.bc.close()


def read_map(path):
    pairs, problems = collections.OrderedDict(), []
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().split("\n")
    except (OSError, UnicodeDecodeError) as e:
        return pairs, ["cannot read the earlier map %s (%s)" % (os.path.basename(path), type(e).__name__)]
    for n, l in enumerate(lines, 1):
        if not l.strip() or l.startswith("#") or l.startswith("local_commit"):
            continue
        f = l.split("\t")
        if len(f) != 2 or not re.fullmatch(r"[0-9a-f]{40}", f[0]) or not re.fullmatch(r"[0-9a-f]{40}", f[1]):
            problems.append("%s line %d is not '<local id> TAB <public id>'" % (os.path.basename(path), n))
            continue
        if f[0] in pairs and pairs[f[0]] != f[1]:
            problems.append("%s line %d: local id listed twice with different public ids" % (os.path.basename(path), n))
        pairs[f[0]] = f[1]
    return pairs, problems


def cmd_verify(a):
    gd, base = a.git_dir, a.base
    fails = []
    try:
        owners = load_owner_emails()
        redact = load_redact_list(a.redact_list)
    except Refused as e:
        print("verify: REFUSED: %s" % e, file=sys.stderr)
        return EXIT_REFUSED
    rx = owner_regex(owners)
    scrub = make_scrub(rx)
    red = Redactions(gd, redact, rx)
    try:
        fails = verify_range(a, gd, base, rx, red, scrub)
    finally:
        red.close()
    for f in fails:
        print(scrub("VERIFY FAIL: " + f))
    return EXIT_VERIFY if fails else 0


def verify_range(a, gd, base, rx, red, scrub):
    fails = []

    def rl(tip):
        return git(gd, "rev-list", "--reverse", "--topo-order", "%s..%s" % (base, tip)).decode().split()

    old, new = rl(a.old_tip), rl(a.new_tip)
    print("commits: old %d, new %d" % (len(old), len(new)))
    if len(old) != len(new):
        fails.append("commit count differs: %d vs %d" % (len(old), len(new)))
    otip = git(gd, "rev-parse", a.old_tip + "^{tree}").decode().strip()
    ntip = git(gd, "rev-parse", a.new_tip + "^{tree}").decode().strip()
    problems, nred = red.tree_pair(otip, ntip)
    if problems:
        fails += ["tip tree: " + p for p in problems]
    elif otip == ntip:
        print("tip tree equal: %s" % ntip)
    else:
        print("tip tree equal to the local one except %d redacted entr%s" % (nred, "y" if nred == 1 else "ies"))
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
        tree_changed_commits, tree_redacted_entries, tree_bad_commits = 0, 0, 0
        prev_old, prev_new = mb_old, mb_new
        for o, n in zip(old, new):
            (oh, om), (nh, nm) = og[o], ng[n]
            if len(oh[b"parent"]) != 1 or len(nh.get(b"parent", [])) != 1:
                fails.append("merge or root commit in range at %s (not supported)" % o[:8])
                break
            if oh[b"parent"][0].decode() != prev_old or nh[b"parent"][0].decode() != prev_new:
                fails.append("parent chain differs at %s" % o[:8])
            for k in (b"author", b"committer", b"encoding"):
                if oh.get(k) != nh.get(k):
                    fails.append("header %s differs at %s -> %s" % (k.decode(), o[:8], n[:8]))
            # trees: equal, except at listed (blob, path) entries whose public blob is byte for byte the redaction of the local one
            problems, nred = red.tree_pair(oh[b"tree"][0].decode(), nh[b"tree"][0].decode())
            if problems:
                tree_bad_commits += 1
                if tree_bad_commits <= 5:
                    fails += ["commit %s -> %s: %s" % (o[:8], n[:8], p) for p in problems[:3]]
            if nred:
                tree_changed_commits += 1
                tree_redacted_entries += nred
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
        print("trees: %d commits differ from the local tree only by redacted listed blobs (%d entries in all); %d commits with a tree problem" % (tree_changed_commits, tree_redacted_entries, tree_bad_commits))
        if tree_bad_commits > 5:
            fails.append("tree problems in %d commits in all (the first 5 are listed)" % tree_bad_commits)
        # global check over the whole range
        allmsg = git(gd, "log", "--format=%B", "%s..%s" % (base, a.new_tip))
        nleft = len(ATTR_LEFT.findall(allmsg))
        print("attribution matches in %s..newtip messages: %d" % (base[:8], nleft))
        if nleft:
            fails.append("%d attribution matches remain" % nleft)
        # identity / dates in the log, in order (belt and braces on top of the header comparison; trees are compared above)
        f = "%an %ae %at %cn %ce %ct"
        lo = git(gd, "log", "--reverse", "--topo-order", "--format=" + f, "%s..%s" % (base, a.old_tip))
        ln = git(gd, "log", "--reverse", "--topo-order", "--format=" + f, "%s..%s" % (base, a.new_tip))
        if lo != ln:
            fails.append("author/committer/date log differs")
        else:
            print("author, committer, dates identical in all %d commits" % len(old))
        # the already published prefix must come out bit-identical: every pair of every earlier map reappears unchanged
        now = dict(zip(old, new))
        for pm in a.prev_map or []:
            prev, problems = read_map(pm)
            fails += problems
            bad = [x for x in prev if x in now and now[x] != prev[x]]
            missing = [x for x in prev if x not in now]
            same = sum(1 for x in prev if x in now and now[x] == prev[x])
            print("earlier map %s: %d pairs, %d reappear unchanged, %d differ, %d are not in this range" % (os.path.basename(pm), len(prev), same, len(bad), len(missing)))
            if bad:
                fails.append("rewrite is not reproducible: %d pairs of %s changed (e.g. %s)" % (len(bad), os.path.basename(pm), bad[0][:8]))
            if missing:
                fails.append("%d pairs of %s do not reappear in this range (e.g. %s)" % (len(missing), os.path.basename(pm), missing[0][:8]))
    # the check that counts: what the clone would publish holds no owner address, whatever the rewrite did or did not do
    found, nblobs, ncommits, nnames = owner_scan_range(gd, base, a.new_tip, rx)
    print("final scan of the rewritten range: %d blobs, %d commits, %d path names; owner addresses found: %d" % (nblobs, ncommits, nnames, len(found)))
    for x in found[:20]:
        fails.append("owner e-mail address in the rewritten range: %s" % x)
    if not fails and a.map:
        with open(a.map, "w") as fh:
            fh.write("local_commit\tpublic_commit\n")
            for o, n in zip(old, new):
                fh.write("%s\t%s\n" % (o, n))
        print("map written: %s (%d rows)" % (a.map, len(old)))
    return fails


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("msgfilter")
    s = sp.add_parser("scan")
    s.add_argument("--git-dir", required=True)
    s.add_argument("--base", required=True)
    s.add_argument("--tip", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--redact-list", default=DEFAULT_REDACT_LIST)
    s.add_argument("--allow-list", default=DEFAULT_ALLOW_LIST)
    r = sp.add_parser("redact-prepare")
    r.add_argument("--git-dir", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--redact-list", default=DEFAULT_REDACT_LIST)
    i = sp.add_parser("indexfilter")
    i.add_argument("--map", required=True)
    v = sp.add_parser("verify")
    v.add_argument("--git-dir", required=True)
    v.add_argument("--base", required=True)
    v.add_argument("--old-tip", required=True)
    v.add_argument("--new-tip", required=True)
    v.add_argument("--map")
    v.add_argument("--prev-map", action="append")
    v.add_argument("--redact-list", default=DEFAULT_REDACT_LIST)
    a = ap.parse_args()
    return {"msgfilter": cmd_msgfilter, "scan": cmd_scan, "redact-prepare": cmd_redact_prepare, "indexfilter": cmd_indexfilter,
            "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
