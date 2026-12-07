#!/usr/bin/env python3
"""Tests of scripts/tools/push_clean.sh and push_clean_lib.py on TOY repositories: no network, no real remote, no real address.

    python3 -m unittest discover -s scripts/tools/tests -p test_push_clean.py      (or: bash scripts/tools/tests/run_tests.sh push_clean)

Every case builds a small repository with a bare local "remote" next to it, copies the tool into it (the copy has only the allowed-URL
line replaced, so the script runs against the toy remote) and runs the REAL script or the REAL library sub-commands. The owner's
address is an invented one at a reserved domain; no address and no key-looking token is written out in this file (they are composed at
run time), because the real scan reads this file too.

PC_TOOLS_SRC: directory with the tool files to test (default: scripts/tools); tests/run_mutants.py points it at a mutated copy.
"""
import datetime
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS_SRC = os.environ.get("PC_TOOLS_SRC") or os.path.abspath(os.path.join(HERE, ".."))


def addr(local, domain):
    return local + "@" + domain


OWNER = addr("casey.owner", "example.org")                  # invented, and at a reserved domain on purpose: the owner check comes first
NOREPLY = addr("4242+toy", "users.noreply.github.com")
STRANGER = addr("jordan.lee", "corp-mail.io")               # looks real, is not reserved, not noreply, not the owner
CRED = "sk-" + "proj-" + "QrstUvwxYz0123456789AbCd"         # key-shaped token, composed here so that this file holds none
CRED2 = "sk-" + "proj-" + "ZyxwVutsRq9876543210DcBa"


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha256(token, kind):
    token = token.encode() if isinstance(token, str) else token
    return hashlib.sha256(token.lower() if kind == "email" else token).hexdigest()


def utc_day(plus_days=0):
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=plus_days)).strftime("%Y%m%d")


def day_in(tz):
    """what `date +%Y%m%d` prints under the POSIX time zone string tz (XXX+12 = UTC minus 12 h, XXX-14 = UTC plus 14 h; no tz database needed)"""
    r = subprocess.run(["date", "+%Y%m%d"], env=dict(os.environ, TZ=tz), capture_output=True)
    return r.stdout.decode().strip()


class Toy:
    """work repository (branch topic) + bare remote with main = the base commit + a copy of the tool + its two tracked lists."""

    def __init__(self, test):
        self.test = test
        self.tmp = tempfile.mkdtemp(prefix="pctoy.")
        test.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.remote = os.path.join(self.tmp, "remote.git")
        self.work = os.path.join(self.tmp, "work")
        self.gitdir = os.path.join(self.work, ".git")
        self.report = os.path.join(self.tmp, "report.md")
        self.clock = 1700000000
        self.nidx = 0
        self.git("init", "-q", "--bare", "-b", "main", self.remote, cwd=self.tmp)
        self.git("init", "-q", "-b", "topic", self.work, cwd=self.tmp)
        self.git("remote", "add", "origin", self.remote)
        self.base = self.commit({"README.md": "base\n"}, "base")
        self.git("push", "-q", "origin", "HEAD:refs/heads/main")
        self.tools = os.path.join(self.work, "scripts", "tools")
        os.makedirs(self.tools)
        for f in ("push_clean.sh", "push_clean_lib.py"):
            shutil.copy2(os.path.join(TOOLS_SRC, f), self.tools)
        self.sh_path = os.path.join(self.tools, "push_clean.sh")
        self.lib_path = os.path.join(self.tools, "push_clean_lib.py")
        self.redact_path = os.path.join(self.tools, "push_clean_redact.tsv")
        self.allow_path = os.path.join(self.tools, "push_clean_allow.tsv")
        with open(self.sh_path) as fh:
            text = fh.read()
        text, n = re.subn(r"(?m)^ALLOWED_URL_RE=.*$", lambda m: "ALLOWED_URL_RE='^/.*remote\\.git$'", text)
        assert n == 1, "the allowed-URL line of the script was not found exactly once"
        with open(self.sh_path, "w") as fh:
            fh.write(text)
        self.write_redact([])
        self.write_allow([])

    # --- environment and processes ---------------------------------------------------------------------------------------
    def env(self, **extra):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PUSH_CLEAN_"))}
        e.update({"HOME": self.home, "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C", "FILTER_BRANCH_SQUELCH_WARNING": "1"})
        e.update(extra)
        return e

    def owner(self, value=OWNER):
        return {"PUSH_CLEAN_OWNER_EMAILS": value}

    def git(self, *args, cwd=None, env=None, inp=None, check=True):
        r = subprocess.run(["git", *args], cwd=cwd or self.work, env=env or self.env(), input=inp, capture_output=True)
        if check and r.returncode:
            raise AssertionError("git %s failed: %s" % (" ".join(args[:2]), r.stderr.decode("utf-8", "replace")[:500]))
        return r.stdout

    def commit(self, files=None, msg="c", author=None, committer=None, remove=(), modes=None):
        files = files or {}
        for path, data in files.items():
            full = os.path.join(self.work, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "wb") as fh:
                fh.write(data if isinstance(data, bytes) else data.encode())
            if modes and path in modes:
                os.chmod(full, modes[path])
        for path in remove:
            os.remove(os.path.join(self.work, path))
        if files or remove:
            self.git("add", "-A", "--", *(list(files) + list(remove)))
        self.clock += 60
        an, ae = author or ("Toy Author", NOREPLY)
        cn, ce = committer or (an, ae)
        ts = "%d +0000" % self.clock
        env = self.env(GIT_AUTHOR_NAME=an, GIT_AUTHOR_EMAIL=ae, GIT_AUTHOR_DATE=ts, GIT_COMMITTER_NAME=cn, GIT_COMMITTER_EMAIL=ce, GIT_COMMITTER_DATE=ts)
        self.git("commit", "-q", "--allow-empty", "-F", "-", env=env, inp=msg.encode())
        return self.tip()

    def tip(self):
        return self.git("rev-parse", "HEAD").decode().strip()

    def write_tsv(self, path, header, rows):
        with open(path, "w") as fh:
            fh.write("\t".join(header) + "\n")
            for r in rows:
                fh.write("\t".join(r) + "\n")

    def write_redact(self, rows):                    # rows: (blob id, path, reason)
        self.write_tsv(self.redact_path, ["blob", "path", "reason"], rows)

    def write_allow(self, entries):                  # entries: (kind, token, path)
        self.write_tsv(self.allow_path, ["kind", "sha256", "path", "reason", "date"],
                       [(k, sha256(t, k), p, "test entry", "2026-01-01") for k, t, p in entries])

    def run_tool(self, *args, env=None):
        r = subprocess.run(["bash", self.sh_path, "--report", self.report, *args], cwd=self.work, env=env or self.env(**self.owner()),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return r.returncode, r.stdout.decode("utf-8", "replace")

    def lib(self, *args, env=None):
        r = subprocess.run([sys.executable, "-I", self.lib_path, *args], cwd=self.work, env=env or self.env(**self.owner()),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return r.returncode, r.stdout.decode("utf-8", "replace")

    def scan(self, tip=None, env=None):
        rc, out = self.lib("scan", "--git-dir", self.gitdir, "--base", self.base, "--tip", tip or self.tip(), "--out", self.report,
                           "--redact-list", self.redact_path, "--allow-list", self.allow_path, env=env)
        try:
            with open(self.report) as fh:
                rep = fh.read()
        except OSError:
            rep = ""
        return rc, out, rep

    def verify(self, old_tip, new_tip, prev_maps=(), env=None):
        self.map_out = os.path.join(self.tmp, "map_out.tsv")
        if os.path.exists(self.map_out):
            os.remove(self.map_out)
        args = ["verify", "--git-dir", self.gitdir, "--base", self.base, "--old-tip", old_tip, "--new-tip", new_tip, "--map", self.map_out,
                "--redact-list", self.redact_path]
        for m in prev_maps:
            args += ["--prev-map", m]
        return self.lib(*args, env=env)

    # --- hand-built "public" chains for verify ----------------------------------------------------------------------------
    def hash_object(self, data):
        return self.git("hash-object", "-w", "--stdin", inp=data).decode().strip()

    def tree_with(self, tree, edits):
        """a tree like `tree` but with entries replaced: edits = {path: (mode, blob id) | None (remove)}"""
        self.nidx += 1
        env = self.env(GIT_INDEX_FILE=os.path.join(self.tmp, "idx.%d" % self.nidx))
        self.git("read-tree", tree, env=env)
        for path, e in edits.items():
            if e is None:
                self.git("update-index", "--force-remove", "--", path, env=env)
            else:
                self.git("update-index", "--add", "--cacheinfo", "%s,%s,%s" % (e[0], e[1], path), env=env)
        return self.git("write-tree", env=env).decode().strip()

    def rewrite(self, old_ids, edit=None, parent=None):
        """copy the chain (oldest first) with commit-tree: same author, committer, dates, message; edit(i, tree) may return another tree."""
        parent = parent or self.base
        out = []
        for i, c in enumerate(old_ids):
            an, ae, ad, cn, ce, cd = self.git("log", "-1", "--date=raw", "--format=%an%x00%ae%x00%ad%x00%cn%x00%ce%x00%cd", c).decode().rstrip("\n").split("\0")
            msg = self.git("cat-file", "commit", c).partition(b"\n\n")[2]
            tree = self.git("rev-parse", c + "^{tree}").decode().strip()
            if edit:
                tree = edit(i, tree) or tree
            env = self.env(GIT_AUTHOR_NAME=an, GIT_AUTHOR_EMAIL=ae, GIT_AUTHOR_DATE=ad, GIT_COMMITTER_NAME=cn, GIT_COMMITTER_EMAIL=ce, GIT_COMMITTER_DATE=cd)
            parent = self.git("commit-tree", tree, "-p", parent, env=env, inp=msg).decode().strip()
            out.append(parent)
        return out

    def remote_branch(self, name="topic"):
        out = self.git("ls-remote", self.remote, "refs/heads/" + name).decode().split()
        return out[0] if out else None


class Base(unittest.TestCase):
    def assertNoOwner(self, text, what="output"):
        self.assertNotIn(OWNER.lower(), text.lower(), "the owner address leaked into the %s" % what)

    def blockers(self, report):
        return re.findall(r"(?m)^- (.*)$", report.split("## BLOCKERS")[1].split("## Warnings")[0]) if "## BLOCKERS" in report else []

    def infos(self, report):
        return report.split("## Info")[1].split("## Identifiers")[0] if "## Info" in report else ""

    def assertBlocked(self, toy, needle=None, env=None):
        rc, out, rep = toy.scan(env=env)
        self.assertEqual(rc, 2, out + rep)
        self.assertNoOwner(out, "console output")
        self.assertNoOwner(rep, "report")
        if needle:
            self.assertIn(needle, out + rep)
        return out, rep

    def assertClean(self, toy, env=None):
        rc, out, rep = toy.scan(env=env)
        self.assertEqual(rc, 0, out + rep)
        self.assertNoOwner(out, "console output")
        self.assertNoOwner(rep, "report")
        return out, rep


# ======================================================================================================================
class OwnerAddressScan(Base):
    """D1: the owner's address is never published and never exempted, except in a blob of the redaction list."""

    def test_owner_in_an_unlisted_blob_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"tool.py": "DEFAULT = '%s'\n" % OWNER})
        out, rep = self.assertBlocked(toy, "owner e-mail address in blob")
        self.assertIn("not on the redaction list", out)

    def test_upper_case_and_mixed_case_variants_are_caught(self):
        for variant in (OWNER.upper(), OWNER.title(), OWNER.swapcase()):
            with self.subTest(variant=variant.replace("@", " at ")):
                toy = Toy(self)
                toy.commit({"x.txt": "contact " + variant + " now\n"})
                self.assertBlocked(toy, "owner e-mail address in blob")

    def test_owner_in_a_binary_blob_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"data.bin": b"\x00\x01\x02" + OWNER.encode() + b"\x00\xff"})
        self.assertBlocked(toy, "owner e-mail address in blob")

    def test_owner_in_a_listed_blob_is_not_a_blocker_and_is_reported(self):
        toy = Toy(self)
        data = ("DEFAULT = '%s'\n" % OWNER).encode()
        toy.commit({"tool.py": data})
        toy.write_redact([(blob_id(data), "tool.py", "test")])
        out, rep = self.assertClean(toy)
        self.assertIn("1 blob(s) to redact", out)
        self.assertIn("listed blob", self.infos(rep))

    def test_a_listed_blob_at_another_path_is_a_blocker(self):
        toy = Toy(self)
        data = ("DEFAULT = '%s'\n" % OWNER).encode()
        toy.commit({"tool.py": data})
        toy.write_redact([(blob_id(data), "elsewhere/tool.py", "test")])
        self.assertBlocked(toy, "owner e-mail address in blob")

    def test_a_listed_blob_that_also_sits_at_an_unlisted_path_is_a_blocker(self):
        toy = Toy(self)
        data = ("DEFAULT = '%s'\n" % OWNER).encode()
        toy.commit({"tool.py": data, "copy/tool_copy.py": data})
        toy.write_redact([(blob_id(data), "tool.py", "test")])
        out, rep = self.assertBlocked(toy, "owner e-mail address in blob")
        self.assertIn("copy/tool_copy.py", out)

    def test_a_blob_with_another_id_is_not_exempted_by_the_list(self):
        toy = Toy(self)
        data = ("DEFAULT = '%s'\n" % OWNER).encode()
        toy.commit({"tool.py": data})
        toy.write_redact([(blob_id(data + b"x"), "tool.py", "test")])
        self.assertBlocked(toy, "owner e-mail address in blob")

    def test_owner_in_a_commit_message_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"}, "note to %s about this\n" % OWNER)
        out, rep = self.assertBlocked(toy, "owner e-mail address in the message of commit")

    def test_owner_in_the_author_email_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"}, author=("Toy Author", OWNER))
        self.assertBlocked(toy, "owner e-mail address in the author of commit")

    def test_owner_in_the_author_name_with_a_noreply_email_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"}, author=("Name " + OWNER, NOREPLY))
        self.assertBlocked(toy, "owner e-mail address in the author of commit")

    def test_owner_in_the_committer_field_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"}, committer=("Name " + OWNER.upper(), NOREPLY))
        self.assertBlocked(toy, "owner e-mail address in the committer of commit")

    def test_owner_in_a_path_name_is_a_blocker_and_never_printed(self):
        toy = Toy(self)
        toy.commit({"docs/" + OWNER + ".txt": "nothing in here\n"})
        out, rep = self.assertBlocked(toy, "owner e-mail address in a path name")
        self.assertIn("[owner address]", out)

    def test_owner_is_a_blocker_even_in_a_vendor_or_licence_path(self):
        toy = Toy(self)
        toy.commit({"third_party/LICENSE": "maintainer: %s\n" % OWNER})
        self.assertBlocked(toy, "owner e-mail address in blob")

    def test_allow_email_re_cannot_exempt_the_owner(self):
        toy = Toy(self)
        toy.commit({"x.txt": "contact %s\n" % OWNER})
        self.assertBlocked(toy, "owner e-mail address in blob", env=toy.env(**toy.owner(), PUSH_CLEAN_ALLOW_EMAIL_RE=".*"))

    def test_an_allow_entry_cannot_exempt_the_owner(self):
        toy = Toy(self)
        toy.commit({"x.txt": "contact %s\n" % OWNER})
        toy.write_allow([("email", OWNER, "x.txt")])
        self.assertBlocked(toy, "owner e-mail address in blob")

    def test_a_clean_range_passes(self):
        toy = Toy(self)
        toy.commit({"a.txt": "nothing private here\n"}, "plain message")
        out, rep = self.assertClean(toy)
        self.assertIn("scan: 0 blockers", out)


class OwnerList(Base):
    """D1a: no default in the source; environment variable, else the file; nothing configured = refusal (fail closed)."""

    def refusal(self, toy, env, needle="owner"):
        rc, out, rep = toy.scan(env=env)
        self.assertEqual(rc, 4, out)
        self.assertIn("REFUSED", out)
        self.assertIn(needle, out)
        self.assertNotIn("scan: 0 blockers", out)

    def test_nothing_configured_refuses(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"})
        self.refusal(toy, toy.env())

    def test_empty_or_blank_environment_variable_refuses(self):
        for value in ("", "  ", " , ,\n", "# only a comment"):
            with self.subTest(value=value):
                toy = Toy(self)
                toy.commit({"a.txt": "a\n"})
                self.refusal(toy, toy.env(PUSH_CLEAN_OWNER_EMAILS=value))

    def test_an_entry_that_is_not_an_address_refuses(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"})
        self.refusal(toy, toy.env(PUSH_CLEAN_OWNER_EMAILS=OWNER + ",not-an-address"))

    def test_a_file_that_cannot_be_read_refuses(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"})
        os.makedirs(os.path.join(toy.home, ".config", "pushclean", "owner_emails"))      # a directory where the file should be
        self.refusal(toy, toy.env())

    def test_the_file_is_used_when_the_variable_is_unset(self):
        toy = Toy(self)
        os.makedirs(os.path.join(toy.home, ".config", "pushclean"))
        path = os.path.join(toy.home, ".config", "pushclean", "owner_emails")
        with open(path, "w") as fh:
            fh.write("# the owner\n\n" + OWNER.upper() + "\n")
        os.chmod(path, 0o600)
        toy.commit({"x.txt": "contact %s\n" % OWNER})
        self.assertBlocked(toy, "owner e-mail address in blob", env=toy.env())

    def test_the_variable_wins_over_the_file(self):
        toy = Toy(self)
        os.makedirs(os.path.join(toy.home, ".config", "pushclean"))
        with open(os.path.join(toy.home, ".config", "pushclean", "owner_emails"), "w") as fh:
            fh.write(OWNER + "\n")
        toy.commit({"x.txt": "contact %s\n" % OWNER})
        rc, out, rep = toy.scan(env=toy.env(PUSH_CLEAN_OWNER_EMAILS=addr("someone.else", "example.org")))
        self.assertEqual(rc, 0, out)             # the file is not read when the variable is set: only the variable's addresses count

    def test_several_addresses_in_the_variable(self):
        toy = Toy(self)
        second = addr("second.person", "example.net")
        toy.commit({"x.txt": "contact %s\n" % second})
        self.assertBlocked(toy, "owner e-mail address in blob", env=toy.env(PUSH_CLEAN_OWNER_EMAILS=OWNER + ", " + second))

    def test_the_shell_script_refuses_and_stops_before_any_rewrite(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"})
        rc, out = toy.run_tool("--dry-run", env=toy.env())
        self.assertEqual(rc, 1, out)
        self.assertIn("refused to run", out)
        self.assertNotIn("[2/4]", out)
        self.assertIsNone(toy.remote_branch())

    def test_the_sources_hold_no_default_address(self):
        with open(os.path.join(TOOLS_SRC, "push_clean_lib.py")) as fh:
            text = fh.read()
        self.assertNotRegex(text, r'PUSH_CLEAN_OWNER_EMAILS"\s*,\s*"[^"]')      # no non-empty default for the variable
        self.assertNotRegex(text, r'OWNER_ENV\s*,\s*"[^"]')


class ReservedDomains(Base):
    """D2: documentation / test domains are information, look-alikes are blockers."""
    RESERVED = [("a", "example.com"), ("b", "sub.example.org"), ("c", "deep.sub.example.net"), ("d", "host.test"), ("e", "mail.example"),
                ("f", "box.invalid"), ("g", "dev.localhost"), ("h", "localhost"), ("i", "EXAMPLE.COM"), ("j", "x.TEST")]
    LOOKALIKES = [("k", "notexample.com"), ("l", "example.com.evil.io"), ("m", "myexample.org"), ("n", "test.com"), ("o", "invalid.org"),
                  ("p", "examples.net"), ("q", "localhost.localdomain"), ("r", "example.comx"), ("s", "testexample")]

    def test_reserved_domains_are_not_blockers_and_are_listed_as_information(self):
        toy = Toy(self)
        toy.commit({"docs/a.txt": "\n".join(addr(l, d) for l, d in self.RESERVED) + "\n"}, "contact " + addr("zed", "example.com") + " for details\n")
        out, rep = self.assertClean(toy)
        info = self.infos(rep)
        self.assertEqual(info.count("reserved-domain e-mail address (documentation / test domain, not a blocker)"), len(self.RESERVED), info)
        self.assertIn("reserved-domain e-mail address in a commit message", info)

    def test_look_alike_domains_are_blockers(self):
        toy = Toy(self)
        toy.commit({"docs/a.txt": "\n".join(addr(l, d) for l, d in self.LOOKALIKES if "." in d) + "\n"})
        out, rep = self.assertBlocked(toy)
        got = [b for b in self.blockers(rep) if b.startswith("e-mail address ")]
        self.assertEqual(len(got), len([1 for _, d in self.LOOKALIKES if "." in d]), "\n".join(got))

    def test_the_reserved_test_is_a_domain_boundary_test(self):
        spec = importlib.util.spec_from_file_location("pcl_under_test", os.path.join(TOOLS_SRC, "push_clean_lib.py"))
        lib = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lib)
        for d in ("example.com", "A.Example.Org", "x.y.example.net", "foo.test", "foo.example", "foo.invalid", "foo.localhost", "localhost", "example.com."):
            self.assertTrue(lib.reserved_domain(d), d)
        for d in ("notexample.com", "example.com.evil.io", "myexample.org", "test.com", "invalid.org", "examples.net", "example.comx",
                  "localhost.localdomain", "gmail.com", "yale.edu", "attest", "contest"):
            self.assertFalse(lib.reserved_domain(d), d)

    def test_a_reserved_commit_identity_is_still_not_noreply(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"}, author=("Toy", addr("toy", "example.com")))
        self.assertBlocked(toy, "non-noreply identity")

    def test_an_unknown_real_looking_address_is_a_blocker_and_is_masked(self):
        toy = Toy(self)
        toy.commit({"docs/a.txt": "write to %s\n" % STRANGER})
        out, rep = self.assertBlocked(toy, "e-mail address jo***@corp-mail.io outside vendor/licence paths")
        self.assertNotIn(STRANGER, out + rep)

    def test_an_unknown_address_in_a_commit_message_is_a_blocker(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"}, "ask %s\n" % STRANGER)
        self.assertBlocked(toy, "e-mail address in a commit message: jo***@corp-mail.io")


class PinnedAllowList(Base):
    """D3: an entry allows only that exact token at that path."""

    def credential_range(self, toy, token=CRED, path="pipeline/tests/test_x.py", extra=None):
        files = {path: 'KEYVAL = "%s"\n' % token}
        files.update(extra or {})
        toy.commit(files)

    def test_an_unpinned_credential_is_a_blocker(self):
        toy = Toy(self)
        self.credential_range(toy)
        out, rep = self.assertBlocked(toy, "possible credential [openai_or_anthropic_sk]")
        self.assertNotIn(CRED, out + rep)

    def test_the_exact_token_at_the_exact_path_is_allowed(self):
        toy = Toy(self)
        self.credential_range(toy)
        toy.write_allow([("credential", CRED, "pipeline/tests/test_x.py")])
        out, rep = self.assertClean(toy)
        self.assertIn("allowed by a pinned entry", self.infos(rep))
        self.assertNotIn(CRED, out + rep)

    def test_the_right_token_at_another_path_is_a_blocker(self):
        toy = Toy(self)
        self.credential_range(toy)
        toy.write_allow([("credential", CRED, "pipeline/tests/test_other.py")])
        self.assertBlocked(toy, "possible credential")

    def test_the_right_path_with_another_token_is_a_blocker(self):
        toy = Toy(self)
        self.credential_range(toy)
        toy.write_allow([("credential", CRED2, "pipeline/tests/test_x.py")])
        self.assertBlocked(toy, "possible credential")

    def test_an_entry_of_the_other_kind_does_not_allow_a_credential(self):
        toy = Toy(self)
        self.credential_range(toy)
        toy.write_allow([("email", CRED, "pipeline/tests/test_x.py")])
        self.assertBlocked(toy, "possible credential")

    def test_a_pinned_token_in_a_blob_that_also_sits_at_an_unpinned_path_is_a_blocker(self):
        toy = Toy(self)
        data = 'KEYVAL = "%s"\n' % CRED
        toy.commit({"pipeline/tests/test_x.py": data, "scripts/copy_of_test_x.py": data})
        toy.write_allow([("credential", CRED, "pipeline/tests/test_x.py")])
        out, rep = self.assertBlocked(toy, "possible credential")
        toy.write_allow([("credential", CRED, "pipeline/tests/test_x.py"), ("credential", CRED, "scripts/copy_of_test_x.py")])
        self.assertClean(toy)

    def test_a_pinned_token_stays_allowed_in_every_blob_version_at_that_path(self):
        toy = Toy(self)
        self.credential_range(toy, extra={"pad.txt": "1\n"})
        toy.commit({"pipeline/tests/test_x.py": 'KEYVAL = "%s"  # again\n' % CRED})
        toy.write_allow([("credential", CRED, "pipeline/tests/test_x.py")])
        self.assertClean(toy)

    def test_an_email_is_allowed_only_at_its_path_with_its_token(self):
        toy = Toy(self)
        toy.commit({"docs/contact.txt": "write to %s\n" % STRANGER})
        toy.write_allow([("email", STRANGER, "docs/contact.txt")])
        out, rep = self.assertClean(toy)
        self.assertIn("allowed by a pinned entry", self.infos(rep))
        toy.write_allow([("email", STRANGER, "docs/other.txt")])
        self.assertBlocked(toy, "e-mail address")
        toy.write_allow([("email", addr("someone.else", "corp-mail.io"), "docs/contact.txt")])
        self.assertBlocked(toy, "e-mail address")
        toy.write_allow([("credential", STRANGER, "docs/contact.txt")])
        self.assertBlocked(toy, "e-mail address")

    def test_an_email_entry_is_matched_lower_cased(self):
        toy = Toy(self)
        toy.commit({"docs/contact.txt": "write to %s\n" % STRANGER.upper()})
        toy.write_allow([("email", STRANGER, "docs/contact.txt")])
        self.assertClean(toy)

    def test_allow_list_problems_refuse(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"})
        good = sha256("x", "credential")
        bad_lists = {
            "no header": "credential\t%s\tp\tr\t2026-01-01\n" % good,
            "plain token instead of a hash": "kind\tsha256\tpath\treason\tdate\ncredential\t%s\tp\tr\t2026-01-01\n" % CRED,
            "unknown kind": "kind\tsha256\tpath\treason\tdate\ntoken\t%s\tp\tr\t2026-01-01\n" % good,
            "bad date": "kind\tsha256\tpath\treason\tdate\ncredential\t%s\tp\tr\tyesterday\n" % good,
            "missing column": "kind\tsha256\tpath\treason\tdate\ncredential\t%s\tp\tr\n" % good,
            "empty field": "kind\tsha256\tpath\treason\tdate\ncredential\t%s\t\tr\t2026-01-01\n" % good,
            "upper-case hash": "kind\tsha256\tpath\treason\tdate\ncredential\t%s\tp\tr\t2026-01-01\n" % good.upper(),
        }
        for name, text in bad_lists.items():
            with self.subTest(problem=name):
                with open(toy.allow_path, "w") as fh:
                    fh.write(text)
                rc, out, rep = toy.scan()
                self.assertEqual(rc, 4, out)
                self.assertIn("REFUSED", out)
                self.assertNotIn(CRED, out)
        os.remove(toy.allow_path)
        rc, out, rep = toy.scan()
        self.assertEqual(rc, 4, out)

    def test_redaction_list_problems_refuse(self):
        toy = Toy(self)
        toy.commit({"a.txt": "a\n"})
        good = blob_id(b"x")
        bad_lists = {
            "no header": "%s\tp\tr\n" % good,
            "short blob id": "blob\tpath\treason\n%s\tp\tr\n" % good[:10],
            "upper-case blob id": "blob\tpath\treason\n%s\tp\tr\n" % good.upper(),
            "missing column": "blob\tpath\treason\n%s\tp\n" % good,
            "empty reason": "blob\tpath\treason\n%s\tp\t\n" % good,
        }
        for name, text in bad_lists.items():
            with self.subTest(problem=name):
                with open(toy.redact_path, "w") as fh:
                    fh.write(text)
                rc, out, rep = toy.scan()
                self.assertEqual(rc, 4, out)
        os.remove(toy.redact_path)
        rc, out, rep = toy.scan()
        self.assertEqual(rc, 4, out)

    def test_the_other_blockers_still_work(self):
        toy = Toy(self)
        toy.commit({".env": "A=1\n", "a.txt": "a\n"}, author=("Toy", addr("toy", "gmail.com")))
        out, rep = self.assertBlocked(toy, "forbidden path in range: .env")
        self.assertIn("non-noreply identity", out + rep)


# ======================================================================================================================
class VerifyRedaction(Base):
    """D1c: step 3 compares every commit pair and scans the REWRITTEN range itself; hand-built public chains."""
    ORIG = ("DEFAULT = '%s'\nagain %s and %s\nplain\n" % (OWNER, OWNER.upper(), OWNER.title())).encode()
    REDACTED = b"DEFAULT = 'REDACTED'\nagain REDACTED and REDACTED\nplain\n"      # written out by hand, not computed by the tool

    def world(self):
        toy = Toy(self)
        c1 = toy.commit({"tool.py": self.ORIG, "README.md": "r1\n"}, "tool\n\nsecond paragraph\n")
        c2 = toy.commit({"README.md": "r2\n"}, "readme")
        c3 = toy.commit({"other.txt": "o\n"}, "other")
        toy.write_redact([(blob_id(self.ORIG), "tool.py", "test")])
        return toy, [c1, c2, c3]

    def public_chain(self, toy, olds, red_blob=None, **kw):
        rb = toy.hash_object(red_blob if red_blob is not None else self.REDACTED)
        return toy.rewrite(olds, edit=lambda i, t: toy.tree_with(t, {"tool.py": ("100644", rb)}), **kw)

    def test_the_exact_redaction_verifies(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        rc, out = toy.verify(olds[-1], news[-1])
        self.assertEqual(rc, 0, out)
        self.assertIn("owner addresses found: 0", out)
        self.assertIn("3 commits differ from the local tree only by redacted listed blobs", out)
        self.assertNoOwner(out)
        self.assertTrue(os.path.exists(toy.map_out))

    def test_no_redaction_at_all_fails(self):
        toy, olds = self.world()
        news = toy.rewrite(olds)
        rc, out = toy.verify(olds[-1], news[-1])
        self.assertEqual(rc, 3, out)
        self.assertIn("is not redacted in the public tree", out)
        self.assertIn("owner e-mail address in the rewritten range", out)
        self.assertNoOwner(out)
        self.assertFalse(os.path.exists(toy.map_out))

    def test_a_tampered_public_blob_fails(self):
        for tampered in (self.REDACTED + b"extra line\n", self.REDACTED.replace(b"REDACTED", b"redacted"), b"", self.ORIG.replace(OWNER.encode(), b"")):
            with self.subTest(tampered=tampered[:20]):
                toy, olds = self.world()
                news = self.public_chain(toy, olds, red_blob=tampered)
                rc, out = toy.verify(olds[-1], news[-1])
                self.assertEqual(rc, 3, out)
                self.assertIn("not a redaction of a listed blob", out)
                self.assertNoOwner(out)

    def test_a_difference_at_an_unlisted_path_fails(self):
        toy, olds = self.world()
        rb = toy.hash_object(self.REDACTED)
        extra = toy.hash_object(b"changed\n")
        news = toy.rewrite(olds, edit=lambda i, t: toy.tree_with(t, {"tool.py": ("100644", rb), "other.txt" if i == 2 else "README.md": ("100644", extra)}))
        rc, out = toy.verify(olds[-1], news[-1])
        self.assertEqual(rc, 3, out)
        self.assertIn("not a redaction of a listed blob", out)

    def test_a_file_added_or_removed_in_the_public_tree_fails(self):
        toy, olds = self.world()
        rb = toy.hash_object(self.REDACTED)
        extra = toy.hash_object(b"extra\n")
        added = toy.rewrite(olds, edit=lambda i, t: toy.tree_with(t, {"tool.py": ("100644", rb), "extra.txt": ("100644", extra)}))
        rc, out = toy.verify(olds[-1], added[-1])
        self.assertEqual(rc, 3, out)
        removed = toy.rewrite(olds, edit=lambda i, t: toy.tree_with(t, {"tool.py": ("100644", rb), "README.md": None}))
        rc, out = toy.verify(olds[-1], removed[-1])
        self.assertEqual(rc, 3, out)

    def test_a_changed_file_mode_fails(self):
        toy, olds = self.world()
        rb = toy.hash_object(self.REDACTED)
        news = toy.rewrite(olds, edit=lambda i, t: toy.tree_with(t, {"tool.py": ("100755", rb)}))
        rc, out = toy.verify(olds[-1], news[-1])
        self.assertEqual(rc, 3, out)

    def test_a_change_in_only_one_middle_commit_is_found(self):
        toy, olds = self.world()
        rb = toy.hash_object(self.REDACTED)
        bad = toy.hash_object(b"junk\n")
        news = toy.rewrite(olds, edit=lambda i, t: toy.tree_with(t, {"tool.py": ("100644", bad if i == 1 else rb)}))
        rc, out = toy.verify(olds[-1], news[-1])
        self.assertEqual(rc, 3, out)

    def test_the_final_scan_alone_catches_every_kind_of_leftover(self):
        """old chain = new chain (nothing rewritten, nothing listed): only the scan of the rewritten range can notice."""
        leaks = {
            "blob": dict(files={"x.txt": "contact %s\n" % OWNER}),
            "binary blob": dict(files={"d.bin": b"\x00" + OWNER.encode() + b"\x00"}),
            "upper-case blob": dict(files={"x.txt": "CONTACT %s\n" % OWNER.upper()}),
            "message": dict(files={"x.txt": "x\n"}, msg="to %s\n" % OWNER),
            "author name": dict(files={"x.txt": "x\n"}, author=("N " + OWNER, NOREPLY)),
            "author email": dict(files={"x.txt": "x\n"}, author=("N", OWNER)),
            "committer name": dict(files={"x.txt": "x\n"}, committer=("N " + OWNER, NOREPLY)),
            "path name": dict(files={"docs/" + OWNER + ".txt": "x\n"}),
        }
        for name, kw in leaks.items():
            with self.subTest(leak=name):
                toy = Toy(self)
                c = toy.commit(**kw)
                rc, out = toy.verify(c, c)
                self.assertEqual(rc, 3, out)
                self.assertIn("owner e-mail address in the rewritten range", out)
                self.assertNoOwner(out)

    def test_verify_refuses_without_an_owner_list(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        rc, out = toy.verify(olds[-1], news[-1], env=toy.env())
        self.assertEqual(rc, 4, out)
        self.assertIn("REFUSED", out)

    def test_unchanged_history_verifies(self):
        toy = Toy(self)
        c1 = toy.commit({"a.txt": "a\n"}, "one")
        c2 = toy.commit({"a.txt": "b\n"}, "two")
        rc, out = toy.verify(c2, toy.rewrite([c1, c2])[-1])
        self.assertEqual(rc, 0, out)
        self.assertIn("tip tree equal:", out)

    def test_a_changed_author_or_message_still_fails(self):
        toy = Toy(self)
        c1 = toy.commit({"a.txt": "a\n"}, "one")
        env = toy.env(GIT_AUTHOR_NAME="Someone Else", GIT_AUTHOR_EMAIL=NOREPLY, GIT_COMMITTER_NAME="Toy Author", GIT_COMMITTER_EMAIL=NOREPLY)
        tree = toy.git("rev-parse", c1 + "^{tree}").decode().strip()
        other = toy.git("commit-tree", tree, "-p", toy.base, env=env, inp=b"one\n").decode().strip()
        rc, out = toy.verify(c1, other)
        self.assertEqual(rc, 3, out)

    # --- D1d: the published prefix ----------------------------------------------------------------------------------------
    def earlier_map(self, toy, olds, news, mutate=None):
        pairs = list(zip(olds, news))
        if mutate:
            pairs = mutate(pairs)
        path = os.path.join(toy.tmp, "commit_map_20200101.tsv")
        with open(path, "w") as fh:
            fh.write("local_commit\tpublic_commit\n" + "".join("%s\t%s\n" % p for p in pairs))
        return path

    def test_earlier_map_pairs_that_reappear_unchanged_pass(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[self.earlier_map(toy, olds, news)])
        self.assertEqual(rc, 0, out)
        self.assertIn("3 reappear unchanged, 0 differ, 0 are not in this range", out)

    def test_an_earlier_pair_with_another_public_id_fails(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        other = lambda pairs: [(pairs[0][0], "1" * 40)] + pairs[1:]
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[self.earlier_map(toy, olds, news, other)])
        self.assertEqual(rc, 3, out)
        self.assertIn("rewrite is not reproducible", out)

    def test_an_earlier_pair_that_is_missing_from_the_range_fails(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        more = lambda pairs: pairs + [("2" * 40, "3" * 40)]
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[self.earlier_map(toy, olds, news, more)])
        self.assertEqual(rc, 3, out)
        self.assertIn("do not reappear in this range", out)

    def test_a_malformed_or_unreadable_earlier_map_fails(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        bad = os.path.join(toy.tmp, "commit_map_bad.tsv")
        with open(bad, "w") as fh:
            fh.write("local_commit\tpublic_commit\nnot-a-pair\n")
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[bad])
        self.assertEqual(rc, 3, out)
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[os.path.join(toy.tmp, "no_such_map.tsv")])
        self.assertEqual(rc, 3, out)

    def test_every_earlier_map_is_checked_not_only_the_first(self):
        toy, olds = self.world()
        news = self.public_chain(toy, olds)
        good = self.earlier_map(toy, olds, news)
        bad = os.path.join(toy.tmp, "commit_map_20200102.tsv")
        with open(bad, "w") as fh:
            fh.write("local_commit\tpublic_commit\n%s\t%s\n" % (olds[0], "4" * 40))
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[good, bad])
        self.assertEqual(rc, 3, out)
        rc, out = toy.verify(olds[-1], news[-1], prev_maps=[bad, good])
        self.assertEqual(rc, 3, out)


# ======================================================================================================================
class EndToEnd(Base):
    """the real script, toy remote: scan, fresh clone, redacting rewrite, verification, (dry run or) push."""
    ORIG = ("DEFAULT = '%s'\nagain %s and %s\nplain\n" % (OWNER, OWNER.upper(), OWNER.title())).encode()
    REDACTED = b"DEFAULT = 'REDACTED'\nagain REDACTED and REDACTED\nplain\n"

    def maps(self, toy):
        """file names of the maps the tool has written into the work repository"""
        d = os.path.join(toy.work, "results", "provenance")
        return sorted(f for f in os.listdir(d) if f.startswith("commit_map_")) if os.path.isdir(d) else []

    def read_map(self, toy):
        """(pairs, path) of the map of the publication that is on the remote now: its name ends in the first 8 digits of the public tip"""
        names = [f for f in self.maps(toy) if f.endswith("_%s.tsv" % toy.remote_branch()[:8])]
        self.assertEqual(len(names), 1, self.maps(toy))
        path = os.path.join(toy.work, "results", "provenance", names[0])
        with open(path) as fh:
            return dict(l.split() for l in fh.read().splitlines()[1:]), path

    def test_dry_run_redacts_the_listed_blob_and_changes_nothing_else(self):
        toy = Toy(self)
        toy.commit({"tool.py": self.ORIG, "docs/note.txt": "keep me\n"}, "add tool")
        toy.commit({"docs/note.txt": "keep me too\n"}, "edit note")
        toy.write_redact([(blob_id(self.ORIG), "tool.py", "test")])
        rc, out = toy.run_tool("--dry-run", "--keep-clone")
        self.assertEqual(rc, 0, out)
        self.assertNoOwner(out)
        self.assertIn("final scan of the rewritten range", out)
        self.assertIn("owner addresses found: 0", out)
        self.assertIn("dry run complete", out)
        clone = re.search(r"clone kept at (\S+)", out).group(1)
        self.addCleanup(shutil.rmtree, clone, True)
        newtip = re.search(r"public tip would be (\w+)", out).group(1)
        cg = os.path.join(clone, "repo", ".git")
        public = subprocess.run(["git", "--git-dir", cg, "cat-file", "blob", newtip + ":tool.py"], capture_output=True).stdout
        self.assertEqual(public, self.REDACTED)
        for rev in ("HEAD", "HEAD~1"):
            local = toy.git("rev-parse", "%s:docs/note.txt" % rev).decode()
            pub = subprocess.run(["git", "--git-dir", cg, "rev-parse", "%s:docs/note.txt" % (newtip if rev == "HEAD" else newtip + "~1")], capture_output=True).stdout.decode()
            self.assertEqual(local, pub)
        history = subprocess.run(["git", "--git-dir", cg, "log", "-p", "--format=fuller", "refs/heads/pc_work"], capture_output=True).stdout.decode("utf-8", "replace")
        self.assertNoOwner(history, "rewritten history")
        self.assertIn("REDACTED", history)
        self.assertFalse(os.path.exists(os.path.join(toy.work, "results", "provenance")), "a dry run writes no map")
        self.assertIsNone(toy.remote_branch())

    def test_a_blob_listed_in_several_commits_is_redacted_in_all_of_them_and_mode_and_neighbours_survive(self):
        toy = Toy(self)
        toy.commit({"tool.py": self.ORIG, "run.sh": "#!/bin/sh\necho hi\n"}, "one", modes={"tool.py": 0o755, "run.sh": 0o755})
        toy.commit({"x.txt": "1\n"}, "two")
        toy.commit({"x.txt": "2\n"}, "three")
        toy.commit({"tool.py": b"DEFAULT = ''\n"}, "four: the address is gone from the file", modes={"tool.py": 0o755})
        toy.write_redact([(blob_id(self.ORIG), "tool.py", "test")])
        rc, out = toy.run_tool("--dry-run", "--keep-clone")
        self.assertEqual(rc, 0, out)
        clone = re.search(r"clone kept at (\S+)", out).group(1)
        self.addCleanup(shutil.rmtree, clone, True)
        cg = os.path.join(clone, "repo", ".git")
        newtip = re.search(r"public tip would be (\w+)", out).group(1)
        for back, expect in ((3, self.REDACTED), (2, self.REDACTED), (1, self.REDACTED), (0, b"DEFAULT = ''\n")):
            rev = "%s~%d" % (newtip, back) if back else newtip
            got = subprocess.run(["git", "--git-dir", cg, "cat-file", "blob", rev + ":tool.py"], capture_output=True).stdout
            self.assertEqual(got, expect, "commit %d from the tip" % back)
            mode = subprocess.run(["git", "--git-dir", cg, "ls-tree", rev, "tool.py", "run.sh"], capture_output=True).stdout.decode().split()
            self.assertEqual(mode[0], "100755")
            self.assertEqual(mode[4], "100755")

    def test_real_run_then_a_longer_branch_keeps_the_published_prefix_and_fast_forwards(self):
        toy = Toy(self)
        a1 = toy.commit({"a.txt": "one\n"}, "one\n\nCo-Authored-By: Claude <" + addr("noreply", "anthropic.com") + ">\n")
        a2 = toy.commit({"a.txt": "two\n"}, "two\n\nGenerated with [Claude Code](https://claude.com/claude-code)\n")
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        map1, map_path = self.read_map(toy)
        self.assertEqual(set(map1), {a1, a2})
        self.assertEqual(toy.remote_branch(), map1[a2])
        self.assertNotEqual(map1[a1], a1)                                  # the attribution lines made the ids differ
        # a longer branch, now with the listed blob
        toy.commit({"tool.py": self.ORIG}, "tool")
        b2 = toy.commit({"a.txt": "three\n"}, "three")
        toy.write_redact([(blob_id(self.ORIG), "tool.py", "test")])
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        self.assertIn("remote branch is an ancestor of the new tip (fast-forward)", out)
        self.assertIn("earlier map", out)
        map2, _ = self.read_map(toy)
        self.assertEqual(map2[a1], map1[a1])
        self.assertEqual(map2[a2], map1[a2])
        self.assertEqual(toy.remote_branch(), map2[b2])
        # what the remote REALLY holds
        chk = os.path.join(toy.tmp, "check")
        toy.git("clone", "-q", "--bare", toy.remote, chk, cwd=toy.tmp)
        log = subprocess.run(["git", "--git-dir", chk, "log", "-p", "--format=fuller", "refs/heads/topic"], capture_output=True).stdout.decode("utf-8", "replace")
        self.assertNoOwner(log, "published history")
        self.assertNotIn("Co-Authored-By: Claude", log)
        self.assertNotIn("Generated with [Claude Code]", log)
        got = subprocess.run(["git", "--git-dir", chk, "cat-file", "blob", "refs/heads/topic:tool.py"], capture_output=True).stdout
        self.assertEqual(got, self.REDACTED)
        anc = subprocess.run(["git", "--git-dir", chk, "merge-base", "--is-ancestor", map1[a2], "refs/heads/topic"]).returncode
        self.assertEqual(anc, 0)
        self.assertNoOwner(out)

    def test_a_list_entry_that_would_change_a_published_commit_is_refused(self):
        toy = Toy(self)
        toy.commit({"tool.py": self.ORIG}, "tool")
        rc, out = toy.run_tool(env=toy.env(**toy.owner(addr("someone.else", "example.org"))))       # published while OWNER was not yet known
        self.assertEqual(rc, 0, out)
        before = toy.remote_branch()
        toy.commit({"x.txt": "x\n"}, "x")
        toy.write_redact([(blob_id(self.ORIG), "tool.py", "test")])
        rc, out = toy.run_tool()
        self.assertEqual(rc, 1, out)
        self.assertIn("rewrite is not reproducible", out)
        self.assertEqual(toy.remote_branch(), before)
        self.assertNoOwner(out)

    def test_a_tampered_or_incomplete_earlier_map_is_refused(self):
        toy = Toy(self)
        toy.commit({"a.txt": "one\n"}, "one")
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        _, path = self.read_map(toy)
        original = open(path).read()
        toy.commit({"a.txt": "two\n"}, "two")
        # tamper: a public id that the rewrite will not reproduce
        lines = original.splitlines()
        local, public = lines[1].split("\t")
        with open(path, "w") as fh:
            fh.write("\n".join(lines[:1] + ["%s\t%s" % (local, "5" * 40)]) + "\n")
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 1, out)
        self.assertIn("rewrite is not reproducible", out)
        # an extra pair whose local commit is not in the range
        with open(path, "w") as fh:
            fh.write(original + "%s\t%s\n" % ("6" * 40, "7" * 40))
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 1, out)
        self.assertIn("do not reappear in this range", out)
        with open(path, "w") as fh:
            fh.write(original)
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 0, out)

    def test_a_blocker_stops_the_run_before_any_rewrite(self):
        toy = Toy(self)
        toy.commit({"tool.py": self.ORIG}, "tool")           # holds the owner address, but is not listed
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 1, out)
        self.assertIn("blockers found", out)
        self.assertNotIn("[2/4]", out)
        self.assertNoOwner(out)
        self.assertIsNone(toy.remote_branch())
        self.assertFalse(os.path.exists(os.path.join(toy.work, "results", "provenance")))

    def test_a_diverged_remote_branch_is_refused(self):
        toy = Toy(self)
        toy.commit({"a.txt": "one\n"}, "one")
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        other = os.path.join(toy.tmp, "other")
        toy.git("clone", "-q", toy.remote, other, cwd=toy.tmp)
        env = toy.env(GIT_AUTHOR_NAME="X", GIT_AUTHOR_EMAIL=NOREPLY, GIT_COMMITTER_NAME="X", GIT_COMMITTER_EMAIL=NOREPLY)
        toy.git("checkout", "-q", "-b", "topic", "origin/topic", cwd=other, env=env)
        with open(os.path.join(other, "foreign.txt"), "w") as fh:
            fh.write("foreign\n")
        toy.git("add", "foreign.txt", cwd=other, env=env)
        toy.git("commit", "-q", "-m", "foreign", cwd=other, env=env)
        toy.git("push", "-q", "origin", "topic", cwd=other, env=env)
        remote = toy.remote_branch()
        toy.commit({"a.txt": "two\n"}, "two")
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 1, out)
        self.assertIn("not an ancestor of the new tip", out)
        self.assertEqual(toy.remote_branch(), remote)

    # --- the map file: its name, and a map is never overwritten ---------------------------------------------------------
    def test_the_map_is_named_with_the_utc_date_and_the_first_8_digits_of_the_public_tip(self):
        zones = ("XXX+12", "XXX-14")        # UTC minus 12 h and UTC plus 14 h: at any moment at least one of them has another calendar date than UTC
        self.assertTrue(any(day_in(z) != utc_day() for z in zones), "this machine ignores TZ: the test would prove nothing")
        toy = Toy(self)
        seen = []
        for i, tz in enumerate(zones):
            local = toy.commit({"a.txt": "%d\n" % i}, "c%d\n\nCo-Authored-By: Claude <%s>\n" % (i, addr("noreply", "anthropic.com")))
            before = utc_day()
            rc, out = toy.run_tool(env=toy.env(TZ=tz, **toy.owner()))
            after = utc_day()
            self.assertEqual(rc, 0, out)
            public = toy.remote_branch()
            self.assertNotEqual(public[:8], local[:8])                   # the attribution line makes the public id differ from the local one
            new = [f for f in self.maps(toy) if f not in seen]
            self.assertEqual(len(new), 1, (new, out))
            seen += new
            m = re.fullmatch(r"commit_map_(\d{8})_([0-9a-f]{8})\.tsv", new[0])
            self.assertIsNotNone(m, new[0])
            self.assertEqual(m.group(2), public[:8], "the 8 digits are those of the PUBLIC tip")
            self.assertIn(m.group(1), (before, after), "under TZ=%s the date in the name is not the UTC date" % tz)
        with open(os.path.join(toy.work, "results", "provenance", "README.md")) as fh:
            self.assertIn("commit_map_<UTC date YYYYMMDD>_<first 8 hex digits of the public tip>.tsv", fh.read())

    def test_a_second_publication_on_the_same_day_leaves_the_first_map_alone(self):
        toy = Toy(self)
        toy.commit({"a.txt": "one\n"}, "one")
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        map1, path1 = self.read_map(toy)
        with open(path1, "rb") as fh:
            first = (fh.read(), os.stat(path1).st_mtime_ns)
        toy.commit({"a.txt": "two\n"}, "two")
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        map2, path2 = self.read_map(toy)
        self.assertEqual(len(self.maps(toy)), 2, self.maps(toy))        # one file per publication
        self.assertNotEqual(path2, path1)
        with open(path1, "rb") as fh:
            self.assertEqual((fh.read(), os.stat(path1).st_mtime_ns), first, "the first map was touched")
        self.assertEqual(len(map2), len(map1) + 1)
        self.assertTrue(all(map2[k] == v for k, v in map1.items()))

    def test_a_map_of_that_name_with_other_content_refuses_the_run_before_the_push_also_in_a_dry_run(self):
        toy = Toy(self)
        toy.commit({"a.txt": "one\n"}, "one")
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 0, out)
        tip8 = re.search(r"public tip would be (\w{8})", out).group(1)
        prov = os.path.join(toy.work, "results", "provenance")
        os.makedirs(prov)
        hand = "local_commit\tpublic_commit\n# a map written by hand\n"          # a valid map without pairs: verification passes, only the name clashes
        decoys = ["commit_map_%s_%s.tsv" % (utc_day(d), tip8) for d in (0, 1)]    # today and, should the run cross UTC midnight, tomorrow
        for name in decoys:
            with open(os.path.join(prov, name), "w") as fh:
                fh.write(hand)
        for args in (("--dry-run",), ()):
            rc, out = toy.run_tool(*args)
            self.assertEqual(rc, 1, out)
            self.assertIn("already exists with different content", out)
            self.assertIn("nothing was pushed", out)
            self.assertNotIn("[4/4]", out)
            self.assertIsNone(toy.remote_branch())
            self.assertEqual(self.maps(toy), sorted(decoys))
            for name in decoys:
                with open(os.path.join(prov, name)) as fh:
                    self.assertEqual(fh.read(), hand)
        for name in decoys:                                                      # a dangling symbolic link of that name counts as "exists" as well
            os.remove(os.path.join(prov, name))
            os.symlink(os.path.join(prov, "nowhere.tsv"), os.path.join(prov, name))
        rc, out = toy.run_tool()
        self.assertEqual(rc, 1, out)
        self.assertIn("already exists with different content", out)
        self.assertIsNone(toy.remote_branch())
        self.assertFalse(os.path.lexists(os.path.join(prov, "nowhere.tsv")), "the tool wrote through the link")
        for name in decoys:                                                      # without the decoys the same run goes through, under the decoys' name
            os.remove(os.path.join(prov, name))
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(self.maps(toy)), 1)
        self.assertIn(self.maps(toy)[0], decoys)

    def test_the_same_tip_run_again_finds_its_map_and_leaves_it_untouched(self):
        toy = Toy(self)
        toy.commit({"a.txt": "one\n"}, "one")
        rc, out = toy.run_tool()
        self.assertEqual(rc, 0, out)
        _, path = self.read_map(toy)
        with open(path, "rb") as fh:
            first = (fh.read(), os.stat(path).st_mtime_ns)
        for args in (("--dry-run",), ()):
            rc, out = toy.run_tool(*args)
            self.assertEqual(rc, 0, out)
            self.assertEqual(self.maps(toy), [os.path.basename(path)])
            with open(path, "rb") as fh:
                self.assertEqual((fh.read(), os.stat(path).st_mtime_ns), first)
        self.assertIn("already holds exactly this content (left untouched)", out)

    def test_a_map_that_appears_while_the_push_runs_is_not_overwritten(self):
        toy = Toy(self)
        toy.commit({"a.txt": "one\n"}, "one")
        rc, out = toy.run_tool("--dry-run")
        self.assertEqual(rc, 0, out)
        tip8 = re.search(r"public tip would be (\w{8})", out).group(1)
        prov = os.path.join(toy.work, "results", "provenance")
        late = "# a map that appeared while the push ran"
        files = [os.path.join(prov, "commit_map_%s_%s.tsv" % (utc_day(d), tip8)) for d in (0, 1)]
        hook = os.path.join(toy.remote, "hooks", "post-receive")                  # runs in the remote when the push has arrived, before the tool goes on
        with open(hook, "w") as fh:
            fh.write("#!/bin/sh\nmkdir -p '%s'\n" % prov)
            for f in files:
                fh.write("echo '" + late + "' > '" + f + "'\n")
        os.chmod(hook, 0o755)
        rc, out = toy.run_tool()
        self.assertEqual(rc, 1, out)
        self.assertIn("appeared with other content while the push ran", out)
        self.assertEqual(toy.remote_branch()[:8], tip8)                           # the push had gone through, as the message says
        self.assertEqual(self.maps(toy), sorted(os.path.basename(f) for f in files))
        for f in files:
            with open(f) as fh:
                self.assertEqual(fh.read(), late + "\n")
        os.remove(hook)                                   # the recovery that the message and docs/PUSH.md describe: remove the files, run again with the same tip
        for f in files:
            os.remove(f)
        rc, out = toy.run_tool("--tip", toy.tip())
        self.assertEqual(rc, 0, out)
        pairs, path = self.read_map(toy)
        self.assertEqual(len(pairs), 1)
        self.assertIn(os.path.basename(path), [os.path.basename(f) for f in files])


class TrackedFiles(unittest.TestCase):
    """the real tracked lists and sources of the tool under test."""

    def load(self):
        spec = importlib.util.spec_from_file_location("pcl_tracked", os.path.join(TOOLS_SRC, "push_clean_lib.py"))
        lib = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lib)
        return lib

    def test_the_tracked_lists_load_and_hold_only_ids_and_hashes(self):
        lib = self.load()
        red = lib.load_redact_list(os.path.join(TOOLS_SRC, "push_clean_redact.tsv"))
        allow = lib.load_allow_list(os.path.join(TOOLS_SRC, "push_clean_allow.tsv"))
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{40}", b) for b, _ in red))
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}", h) for _, h, _ in allow.rows))
        with open(os.path.join(TOOLS_SRC, "push_clean_allow.tsv")) as fh:
            self.assertNotRegex(fh.read(), r"sk-[A-Za-z0-9_\-]{8,}")

    def test_no_file_of_the_tool_or_its_description_holds_an_owner_address(self):
        lib = self.load()
        try:
            owners = lib.load_owner_emails()
        except lib.Refused:
            self.skipTest("no owner address configured on this machine")
        rx = lib.owner_regex(owners)
        files = [os.path.join(TOOLS_SRC, f) for f in sorted(os.listdir(TOOLS_SRC)) if os.path.isfile(os.path.join(TOOLS_SRC, f))]
        files += [os.path.join(TOOLS_SRC, "tests", f) for f in sorted(os.listdir(HERE)) if f.endswith((".py", ".sh"))]
        files += [os.path.join(TOOLS_SRC, "..", "..", "docs", "PUSH.md")]
        hits = 0
        for f in files:
            if os.path.isfile(f):
                with open(f, "rb") as fh:
                    hits += 1 if rx.search(fh.read()) else 0
        self.assertEqual(hits, 0, "%d file(s) of the tool hold an owner address" % hits)


if __name__ == "__main__":
    unittest.main()
