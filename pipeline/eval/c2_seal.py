"""Sealing kit of the CONFIRM-2 test (confirm2/DESIGN_chain.md; docs/CONFIRM2_PREREG.md).  NOTHING HERE RUNS A METHOD OR OPENS A SCAN'S PIXELS, DEPTH OR GROUND TRUTH: it lists, counts, checks that files exist and QA JSONs say ok,
and hashes bytes (the same rule as eval.frozen_seal, whose functions it imports and does not copy).

SEAL2 has the schema of the CONFIRM-1 SEAL.json (keys files, lists {root: {T0, T2}}, scene_ids, scene_list_sha256, meta_sha256, summary / QA / tree digests, commit, command, sealed_at, ...) plus extra keys, and sits beside
META.json and lists/<root>/{T0,T2}.txt, so that `eval.frozen_seal verify` and `eval.frozen_score --seal` run on it UNCHANGED (frz_all.sh passes the seal path, takes the seal dir from it and reads META.json and lists/ there).

    python -m eval.c2_seal lists  --ids PRIMARY --stock-root R --t2-root R --rep-root rep2=R --rep-root rep3=R [--var-root R] --qa-dir D --qa-rep-dir D --summary S --out DIR [...]     checks + lists + CHECK.json
    python -m eval.c2_seal meta   --ids PRIMARY --summary S --out META.json                                                                                    META.json only
    python -m eval.c2_seal seal   (the arguments of `lists`) --code CODE --commit SHA [--extra P ...] [--extra-abs NAME=PATH ...] [--require-roots a,b] [--workers N]             lists + META + digests + SEAL2.json
    python -m eval.c2_seal verify SEAL2.json --code CODE [--require-roots a,b]                                                                                                     frozen_seal.verify + the checks of this kit
    python -m eval.c2_seal check-commit --seal SEAL.json [--paths P ...] [--commit REV] [--repo DIR] [--allow P ...] [--extra P ...]                                               path guard / seal against a git commit
    python -m eval.c2_seal entry  SEAL2.json                                                                                                                                       the COORDINATION text

REQUIRED PATHS (decision B4).  scripts/bouchet/frz_c2_required_paths.txt is DATA (one repository path per line, # comments): the files the sealed commit must contain (the replay, the arm scorer, the kit and the launcher, their tests, the
pre-registration).  `seal` reads it from the code dir BEFORE it writes anything (and again after it has hashed the files), `check-commit --commit REV` reads it from the commit; both refuse with exit code 4 (EXIT_REQUIRED; 1 and 2 are the
other refusals) when the list is missing, unusable or empty, when a listed path is not in the commit, or when a listed path is not among the files the seal hashes (a path outside pipeline/ and the frz_ scripts needs `--extra`).  The list is
hashed like any other file: '.txt' is not in eval.frozen_config.HASH_TREE_EXT, so `seal` adds it as an implicit extra.  `check-commit` asks a CONFIRM-2 seal (schema c2_seal/1) what it hashes; without one it applies the rules of `seal` to the commit.

Roots written to lists/ (one frz_all.sh chain each): main = stock / capture 1; rep2, rep3 = stock / repeat; v3b_nom, v3b_high = var/<v>/stock / var/<v>/T2 (iphone_v2 scans are not the variants); s9 = stock / stock (S9 analog; optional).  The s9 root cannot share SEAL2 with main (frozen_score.seal_problems wants the main scenes to EQUAL scene_ids and every other root's scenes INSIDE them, the s9 scenes are
outside the primary list): a companion seal s9seal/SEAL2_S9.json with the same `files` and its own scene_ids / META.json / lists/main is written in the same call.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import shlex
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from eval import frozen_config as C
from eval import frozen_seal as FS

SEAL_NAME = "SEAL2.json"
FLAT_NAME, FILES_SHA_NAME, ABSENT_NAME = "SEAL2.flat", "SEAL2.files.sha256", "SEAL2.absent"
COMPANION_DIR, COMPANION_NAME = "s9seal", "SEAL2_S9.json"
REPS = ("rep2", "rep3")
VARIANTS = tuple(FS.VARIANTS)
ROOTS_REGISTERED = ("main", *REPS, *VARIANTS, "s9")      # the roots of the test (pre-registration 2.1); there is no root e2only: its scenes are not run and stay sealed
LABEL_FRAMES = {"stock": FS.N_STOCK, "T2": FS.N_T2, "rep2": FS.N_T2, "rep3": FS.N_T2}
VAR_LABELS_DEFAULT = ("stock", "T2", "rep2", "rep3")
MIN_N_DEFAULT = FS.MIN_N_DEFAULT
SCHEMA = "c2_seal/1"
# the keys of the CONFIRM-1 SEAL.json: SEAL2 must hold every one of them (the extra keys are ours)
CONFIRM1_KEYS = ("sealed_at", "commit", "n_scenes", "underpowered", "scene_list_sha256", "scene_ids", "lists", "meta_sha256", "summary_sha256", "summary_inputs_digest", "qa_digest", "trees", "files", "sset", "s9",
                 "by_recipe", "by_family_status", "command")


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def fail(msg: str, code: int = 2):
    print(json.dumps({"sealed": False, "error": msg}))
    sys.exit(code)


def kv_paths(items, what: str) -> dict[str, Path]:
    out: dict[str, Path] = {}
    for it in items or []:
        if "=" not in it:
            raise SystemExit(f"{what}: expected NAME=PATH, got {it!r}")
        k, v = it.split("=", 1)
        if k in out:
            raise SystemExit(f"{what}: {k} given twice")
        out[k] = Path(v)
    return out


def parse_range(s: str | None):
    if not s:
        return None
    lo, hi = s.split(":")
    return int(lo), int(hi)


def files_digest(files: dict) -> str:
    return FS.sha256_text("\n".join(f"{k}\t{files[k]}" for k in sorted(files)) + "\n")


def ids_digest(ids) -> str:
    return FS.sha256_text("\n".join(sorted(ids)) + "\n")


def qa_digest(paths_by_scene: dict[str, Path]) -> str:
    return FS.sha256_text("\n".join(f"{s}\t{FS.sha256_file(p)}" for s, p in sorted(paths_by_scene.items())) + "\n")


class Layout:
    """Where the scans and QA records of every capture live; <root>/<scene id> for each, var_root/<variant>/<label>/<scene id> for the sensor variants."""

    def __init__(self, stock_root, t2_root, rep_roots=None, var_root=None, qa_dir=None, qa_rep_dir=None):
        self.stock_root, self.t2_root = Path(stock_root), Path(t2_root)
        self.rep_roots = {k: Path(v) for k, v in (rep_roots or {}).items()}
        self.var_root = Path(var_root) if var_root else None
        self.qa_dir = Path(qa_dir) if qa_dir else None
        self.qa_rep_dir = Path(qa_rep_dir) if qa_rep_dir else None

    def scan(self, label: str, sid: str, variant: str | None = None) -> Path:
        if variant:
            return self.var_root / variant / label / sid
        if label == "stock":
            return self.stock_root / sid
        if label == "T2":
            return self.t2_root / sid
        return self.rep_roots[label] / sid

    def all_paths(self) -> list[Path]:
        return [p for p in (self.stock_root, self.t2_root, *self.rep_roots.values(), self.var_root, self.qa_dir, self.qa_rep_dir) if p is not None]


def layout_from_args(a) -> Layout:
    return Layout(a.stock_root, a.t2_root, kv_paths(a.rep_root, "--rep-root"), a.var_root, a.qa_dir, a.qa_rep_dir)


def read_primary(path, sid_range=None) -> list[str]:
    try:
        ids = sorted(FS.read_ids(path))
    except ValueError as e:
        raise SystemExit(str(e))
    if not ids:
        raise SystemExit(f"{path}: no scene ids")
    bad = out_of_range(ids, sid_range)
    if bad:
        raise SystemExit(f"{path}: scene ids outside s{sid_range[0]}-s{sid_range[1] - 1}: {bad[:5]}")
    return ids


def out_of_range(ids, sid_range) -> list[str]:
    if not sid_range:
        return []
    lo, hi = sid_range
    return [s for s in ids if not (s[:1] == "s" and s[1:].isdigit() and lo <= int(s[1:]) < hi)]


def read_ok_lists(items) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for rep, p in kv_paths(items, "--rep-ok").items():
        out[rep] = set(FS.read_ids(p))
    return out


def summary_problems(ids, summary: dict, reps) -> list[str]:
    """The primary list against the capture summary's own flags (only the flags the summary carries): every listed scene is in the summary, is flagged primary / all-four / repeat-ok where the summary says so, and the summary's primary
    set is not larger than the list."""
    probs: list[str] = []
    sc = summary.get("scenes", {})
    for s in ids:
        m = sc.get(s)
        if m is None:
            probs.append(f"{s}: not in the summary's scenes")
            continue
        if m.get("in_primary") is False:
            probs.append(f"{s}: the summary says it is not in the primary list")
        if m.get("all4") is False:
            probs.append(f"{s}: the summary says it does not pass all four captures")
        for rep in reps:
            if m.get(f"{rep}_ok") is False:
                probs.append(f"{s}: the summary says {rep} is not ok")
    if any(m.get("in_primary") is not None for m in sc.values()):
        extra = sorted(s for s, m in sc.items() if m.get("in_primary") and s not in set(ids))
        if extra:
            probs.append(f"the summary's primary scenes are not all in the list: {extra[:5]}")
    return probs


def s9_scenes(summary: dict, primary: list[str]) -> list[str]:
    """The accepted scenes outside the all-four list (S9 analog): every scene of the summary whose `all4` flag is false; the primary scenes are never among them."""
    sc = summary.get("scenes", {})
    out = sorted(s for s, m in sc.items() if m.get("all4") is False)
    inter = sorted(set(out) & set(primary))
    if inter:
        raise SystemExit(f"scenes flagged not-all4 are in the primary list: {inter[:5]}")
    return out


# ------------------------------------------------------------------------------------------------------------------------------ checks and the plan
def build_plan(a, layout: Layout, summary: dict | None) -> dict:
    """Everything that can be said about the roots before a byte is hashed: the scenes of every root, the problems per scene (an empty `problems` = every check passed)."""
    ids = read_primary(a.ids, parse_range(a.sid_range))
    n = len(ids)
    probs: dict[str, list[str]] = {}

    def add(key, msg):
        probs.setdefault(key, []).append(msg)

    rep_ok = read_ok_lists(a.rep_ok)
    if summary is not None:
        for m in summary_problems(ids, summary, list(layout.rep_roots)):
            add("(summary)", m)
    roots: dict[str, dict] = {}

    def stock(s):
        return layout.scan("stock", s)

    roots["main"] = {"ids": ids, "T0": stock, "T2": lambda s: layout.scan("T2", s)}
    for s in ids:
        for p in FS.check_scan(layout.scan("stock", s), FS.N_STOCK):
            add(s, f"stock: {p}")
        for p in FS.check_scan(layout.scan("T2", s), FS.N_T2):
            add(s, f"t2: {p}")
        if layout.qa_dir is not None:
            for p in FS.check_qa(layout.qa_dir, s):
                add(s, f"qa: {p}")
    for rep in sorted(layout.rep_roots):
        ok = rep_ok.get(rep)
        rids = [s for s in ids if ok is None or s in ok]
        if len(rids) != n and not a.allow_partial_repeats:
            add(rep, f"{n - len(rids)} primary scenes have no valid {rep} (not in its ok list): {sorted(set(ids) - set(rids))[:5]}")
        for s in rids:
            for p in FS.check_scan(layout.scan(rep, s), FS.N_T2):
                add(s, f"{rep}: {p}")
            if layout.qa_rep_dir is not None:
                for p in FS.check_qa(layout.qa_rep_dir / rep, s):
                    add(s, f"{rep} qa: {p}")
        roots[rep] = {"ids": rids, "T0": stock, "T2": (lambda s, rep=rep: layout.scan(rep, s))}
    var_labels = tuple(x for x in (a.var_labels or "").split(",") if x) if layout.var_root is not None else ()
    if layout.var_root is not None:
        for v in VARIANTS:
            vids = [s for s in ids if not FS.check_scan(layout.scan("stock", s, v), FS.N_STOCK) and not FS.check_scan(layout.scan("T2", s, v), FS.N_T2)]
            missing = sorted(set(ids) - set(vids))
            if missing and not a.allow_partial_variants:
                add(v, f"{len(missing)} primary scenes lack a complete {v} stock or capture 1 scan: {missing[:5]}")
            roots[v] = {"ids": vids, "T0": (lambda s, v=v: layout.scan("stock", s, v)), "T2": (lambda s, v=v: layout.scan("T2", s, v)), "missing": missing}
            for lab in var_labels:
                if lab in ("stock", "T2") or lab not in roots or a.allow_partial_variants:
                    continue
                for s in roots[lab]["ids"]:
                    for p in FS.check_scan(layout.scan(lab, s, v), LABEL_FRAMES[lab]):
                        add(s, f"{v}/{lab}: {p}")
    s9: list[str] = []
    if not a.no_s9 and summary is not None:
        s9 = s9_scenes(summary, ids)
        for s in s9:
            for p in FS.check_scan(stock(s), FS.N_STOCK):
                add(s, f"s9 stock: {p}")
            if layout.qa_dir is not None:
                q = layout.qa_dir / f"{s}.json"
                if not q.is_file():
                    add(s, "s9: no QA json")
                elif json.loads(q.read_text()).get("stock_ok") is not True:
                    add(s, "s9: the QA record does not say stock_ok")
    for s in out_of_range(s9, parse_range(a.sid_range)):
        add(s, f"s9: scene id outside the id range {a.sid_range}")
    if s9:
        roots["s9"] = {"ids": s9, "T0": stock, "T2": stock}
    require = [x for x in (a.require_roots or "").split(",") if x]
    for r in require:
        if r not in roots:
            add("(roots)", f"required root {r} was not built (missing input?)")
    return {"ids": ids, "n": n, "underpowered": n < a.min_n, "problems": probs, "roots": roots, "s9": s9, "var_labels": var_labels, "t2_of": (lambda s: layout.scan("T2", s))}


def check_record(plan: dict, a) -> dict:
    return {"n_scenes": plan["n"], "min_n": a.min_n, "underpowered": plan["underpowered"], "problems": plan["problems"], "roots": {k: len(v["ids"]) for k, v in plan["roots"].items()},
            "n_s9": len(plan["s9"]), "sid_range": a.sid_range, "qa_dir": str(a.qa_dir) if a.qa_dir else None,
            "qa_rep_dir": str(a.qa_rep_dir) if a.qa_rep_dir else None}


def guard_paths(a, layout: Layout) -> None:
    """Refusals that need no data: forbidden substrings in any path (the rehearsal may not touch the second sealed set), and a deployed code dir whose COMMIT file is not the commit being sealed."""
    forb = [x for x in (a.forbid_paths or "").split(",") if x]
    paths = [a.out, *layout.all_paths(), a.ids]
    if getattr(a, "code", None):
        paths.append(a.code)
    for p in paths:
        for f in forb:
            if f in str(p):
                raise SystemExit(f"REFUSED: the path {p} contains {f!r} (forbidden for this run)")


def commit_of(a) -> str:
    code = Path(a.code)
    given = a.commit
    f = code / "COMMIT"
    if given is None or given == "unknown":
        raise SystemExit("REFUSED: --commit (the full sha of the sealed commit) is required")
    if f.is_file() and not given.startswith(f.read_text().strip()):
        raise SystemExit(f"REFUSED: the code dir holds commit {f.read_text().strip()} but --commit is {given}")
    return given


# ------------------------------------------------------------------------------------------------------------------------------ writing
def write_json(p: Path, obj) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, sort_keys=True))


def write_roots(out: Path, plan: dict, sset: str) -> dict:
    """lists/<root>/{T0,T2}.txt by frozen_seal.write_lists (no root has derived scans: there is no root e2only)."""
    lists: dict[str, dict] = {}
    for name, r in plan["roots"].items():
        lists[name] = FS.write_lists(out, name, sset, r["ids"], r["T0"], r["T2"])
        if r.get("missing"):
            lists[name]["missing"] = r["missing"]
    return lists


def digest_trees(layout: Layout, plan: dict, workers: int) -> dict:
    trees: dict[str, dict] = {}

    def put(key, dirs, **kw):
        sha, n = FS.tree_digest(dirs, workers=workers, **kw)
        trees[key] = {"sha256": sha, "n_files": n}

    main = plan["roots"]["main"]["ids"]
    for lab, pref in (("stock", "stock"), ("T2", "t2")):
        dirs = [layout.scan(lab, s) for s in main]
        put(f"{pref}_scans", dirs, skip_sub="gt")
        put(f"{pref}_gt", dirs, sub="gt")
    for rep in sorted(layout.rep_roots):
        dirs = [layout.scan(rep, s) for s in plan["roots"][rep]["ids"]]
        put(f"{rep}_scans", dirs, skip_sub="gt")
        put(f"{rep}_gt", dirs, sub="gt")
    if layout.var_root is not None:
        for v in VARIANTS:
            for lab in plan["var_labels"]:
                if lab not in ("stock", "T2") and lab not in plan["roots"]:
                    continue
                base = main if lab in ("stock", "T2") else plan["roots"][lab]["ids"]
                ds = [layout.scan(lab, s, v) for s in base if s in set(plan["roots"][v]["ids"])]
                put(f"{v}/{lab}", ds)
    if plan["s9"]:
        dirs = [layout.scan("stock", s) for s in plan["s9"]]
        put("s9_stock_scans", dirs, skip_sub="gt")
        put("s9_stock_gt", dirs, sub="gt")
    return trees


def qa_digests(layout: Layout, plan: dict) -> dict:
    out: dict = {"qa_digest": None, "qa_rep_digest": {}, "qa_s9_digest": None}
    if layout.qa_dir is not None:
        out["qa_digest"] = qa_digest({s: layout.qa_dir / f"{s}.json" for s in plan["roots"]["main"]["ids"]})
        if plan["s9"]:
            out["qa_s9_digest"] = qa_digest({s: layout.qa_dir / f"{s}.json" for s in plan["s9"]})
    if layout.qa_rep_dir is not None:
        for rep in sorted(layout.rep_roots):
            out["qa_rep_digest"][rep] = qa_digest({s: layout.qa_rep_dir / rep / f"{s}.json" for s in plan["roots"][rep]["ids"]})
    return out


def hash_extras(code: Path, extras: list[str]) -> dict[str, str]:
    """{relative path: sha256} of every extra file (a directory = every file under it); an extra that does not exist is an error."""
    out: dict[str, str] = {}
    for rel in extras:
        p = code / rel
        if p.is_file():
            out[str(Path(rel))] = FS.sha256_file(p)
        elif p.is_dir():
            got = C.tree_hashes(code, rel, None)
            if not got:
                raise SystemExit(f"REFUSED: the extra directory {rel} holds no file")
            out.update(got)
        else:
            raise SystemExit(f"REFUSED: the extra path {rel} does not exist in {code}")
    return out


def hash_extras_abs(items) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for name, p in kv_paths(items, "--extra-abs").items():
        if not p.is_file():
            raise SystemExit(f"REFUSED: --extra-abs {name}: {p} is not a file")
        out[name] = {"path": str(p), "sha256": FS.sha256_file(p), "size": p.stat().st_size}
    return out


def flat_lines(seal: dict, companion: dict | None, companion_sha: str | None) -> list[str]:
    L = [f"schema {SCHEMA}", f"commit {seal['commit']}", f"n_scenes {seal['n_scenes']}", f"scene_list_sha256 {seal['scene_list_sha256']}", f"meta_sha256 {seal['meta_sha256']}",
         f"files_digest {seal['files_digest']}", f"n_files {len(seal['files'])}"]
    if seal.get("env_record_sha256"):
        L.append(f"env_record_sha256 {seal['env_record_sha256']}")
    for root in sorted(seal["lists"]):
        for cap in ("T0", "T2"):
            L.append(f"list {root} {cap} {seal['lists'][root][cap]}")
    if companion is not None:
        L += [f"s9seal_sha256 {companion_sha}", f"s9seal_meta_sha256 {companion['meta_sha256']}", f"s9seal_scene_list_sha256 {companion['scene_list_sha256']}"]
        for cap in ("T0", "T2"):
            L.append(f"s9seal list main {cap} {companion['lists']['main'][cap]}")
    return L


def files_sha_lines(files: dict) -> tuple[list[str], list[str]]:
    """`sha256sum -c` lines (hash, two spaces, path relative to the code dir) for the present files and the paths that must be ABSENT."""
    bad = [k for k in files if any(c in k for c in "\n\\\r")]
    if bad:
        raise SystemExit(f"REFUSED: unusable file names in the seal: {bad[:3]}")
    present = [f"{files[k]}  {k}" for k in sorted(files) if files[k]]
    absent = [k for k in sorted(files) if not files[k]]
    return present, absent


def by_counts(meta: dict, ids, key: str) -> dict:
    return dict(Counter(str(meta["scenes"][s].get(key)) for s in ids if s in meta["scenes"]))


# ------------------------------------------------------------------------------------------------------------------------------ the required paths (decision B4)
REQUIRED_LIST = "scripts/bouchet/frz_c2_required_paths.txt"      # DATA, committed with the code it guards ('.txt' is not in eval.frozen_config.HASH_TREE_EXT: `seal` hashes it as an implicit extra)
EXIT_REQUIRED = 4                                                  # the exit code of every refusal about the required paths (`seal` and `check-commit`; 1 and 2 are the other refusals)


def parse_required(text: str) -> list[str]:
    """The paths of the list: one repository path per line; a blank line and a line whose first character after the blanks is # are comments.  A path that has an empty part (so: an absolute path, `a//b`, a trailing
    slash), a '.' or '..' part, a backslash or a control character, or that is listed twice makes the WHOLE list unusable (ValueError): a list that cannot be read exactly is never read leniently."""
    out: list[str] = []
    for n, raw in enumerate(text.splitlines(), 1):
        ln = raw.strip()
        if not ln or ln.startswith("#"):
            continue
        if "\\" in ln or any(ord(c) < 32 for c in ln) or any(part in ("", ".", "..") for part in ln.split("/")):
            raise ValueError(f"line {n}: {ln!r} is not a plain relative file path")
        if ln in out:
            raise ValueError(f"line {n}: {ln} is listed twice")
        out.append(ln)
    return out


def required_problems(text: str | None, exists, hashed=None) -> list[str]:
    """What is wrong with the list (its text, None = the file is missing in the commit) and the commit it guards; [] = nothing.  `exists(path)`: the commit holds the file.  `hashed(path)`: the seal hashes it (None = not asked yet:
    `seal` asks the first question before it hashes anything and both afterwards).  The list file itself must be hashed too."""
    if text is None:
        return [f"the list of required paths {REQUIRED_LIST} is missing in the commit"]
    try:
        paths = parse_required(text)
    except ValueError as e:
        return [f"the list of required paths {REQUIRED_LIST} is unusable: {e}"]
    if not paths:
        return [f"the list of required paths {REQUIRED_LIST} is empty (a list without a path lets every commit through)"]
    probs = []
    gone = [p for p in paths if not exists(p)]
    if gone:
        probs.append(f"{len(gone)} required path(s) are missing in the commit: " + ", ".join(gone[:10]) + (" ..." if len(gone) > 10 else ""))
    if hashed is not None:
        loose = [p for p in [*paths, REQUIRED_LIST] if exists(p) and not hashed(p)]
        if loose:
            probs.append(f"{len(loose)} required path(s) are not among the files the seal hashes (a file outside pipeline/ and scripts/bouchet/frz_* needs --extra): " + ", ".join(loose[:10]) + (" ..." if len(loose) > 10 else ""))
    return probs


def refuse_required(probs: list[str]) -> None:
    """Nothing when `probs` is empty; else one JSON line on stdout, one REFUSED line per problem on stderr, exit code EXIT_REQUIRED."""
    if not probs:
        return
    print(json.dumps({"sealed": False, "refused": "required paths", "problems": probs}))
    for p in probs:
        print(f"REFUSED (required paths): {p}", file=sys.stderr)
    sys.exit(EXIT_REQUIRED)


def read_required(code: Path) -> str | None:
    f = Path(code) / REQUIRED_LIST
    return f.read_bytes().decode("utf-8", errors="replace") if f.is_file() else None


def would_hash(names, extras=()) -> set[str]:
    """The repository paths among `names` (the files of a commit) that `seal` hashes: the rules of eval.frozen_config.defining_files (the documented core lists, the pipeline tree, the frz_ scripts of scripts/bouchet), the `--extra`
    paths (a file, or a directory = every file under it) and the list of required paths (an implicit extra).  data/ is untracked and not predicted."""
    ex = [str(Path(x)) for x in extras] + [REQUIRED_LIST]
    out: set[str] = set()
    for n in names:
        p = Path(n)
        cached = any(x in p.parts for x in C.SKIP_PARTS) or p.name.endswith(".pyc")
        by_rule = n in C.CODE_FILES or n in C.CONFIG_FILES or n in C.HASH_SINGLE or (
            not cached and p.suffix in C.HASH_TREE_EXT and (n.startswith("pipeline/") or (n.startswith("scripts/bouchet/") and p.name.startswith("frz_"))))
        if by_rule or any(n == x or (n.startswith(x + "/") and not cached) for x in ex):
            out.add(n)
    return out


def commit_names(repo: Path, rev: str) -> list[str]:
    return subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", rev], capture_output=True).stdout.decode().splitlines()


def commit_required_problems(repo: Path, rev: str, seals, extras=()) -> list[str]:
    """The required-paths check of `check-commit`: the list is read from the commit; a CONFIRM-2 seal among `seals` (schema c2_seal/1) says what is hashed, without one the rules of `seal` (plus `extras`) are applied to the commit's files."""
    blob = git_blobs(repo, rev, [REQUIRED_LIST])[REQUIRED_LIST]
    names = set(commit_names(repo, rev))
    c2 = [d["files"] for d in (json.loads(Path(s).read_text()) for s in seals) if d.get("schema") == SCHEMA]
    predicted = would_hash(names, extras)
    hashed = (lambda p: all(bool(f.get(p)) for f in c2)) if c2 else (lambda p: p in predicted)
    return required_problems(None if blob is None else blob.decode("utf-8", errors="replace"), lambda p: p in names, hashed)


FIRST_SEAL = "results/confirm/sealed/SEAL.json"
FIRST_SEAL_DOCS = ("docs/CONFIRM_PREREG.md", "docs/FROZEN_CONFIG.md")     # the two documents of the first seal that frz_c2_deploy.sh takes from commit c07844f3: the deployed copy IS the first seal's version, whatever the sealed commit's blob is


def read_first_files(code: Path) -> dict | None:
    try:
        return json.loads((Path(code) / FIRST_SEAL).read_text())["files"]
    except (OSError, ValueError, KeyError):
        return None


def first_seal_doc_problems(files: dict, first_files: dict | None) -> list[str]:
    """Where a seal hashes one of FIRST_SEAL_DOCS it must be the FIRST SEAL's version of it.  The two rules of 8.3 ('the documents the text cites, as blobs of the sealed commit' and the 810 files of the first seal) cannot both hold for a document that
    changed after the first seal (docs/CONFIRM_PREREG.md did): the deploy takes the two documents from c07844f3, so the code dir (which the seal hashes and every job verifies) holds the first seal's version, and this refusal makes that so."""
    if first_files is None:
        return [f"the first seal ({FIRST_SEAL}) cannot be read in the code dir: {list(FIRST_SEAL_DOCS)} cannot be compared with it"]
    return [f"{p}: hashed {str(files[p])[:12]}, but the first seal has {str(first_files.get(p))[:12]} (frz_c2_deploy.sh takes this document from commit c07844f3)" for p in FIRST_SEAL_DOCS if files.get(p) and files[p] != first_files.get(p)]


def seal(a) -> dict:
    code, out = Path(a.code), Path(a.out)
    layout = layout_from_args(a)
    guard_paths(a, layout)
    commit = commit_of(a)
    if (out / SEAL_NAME).exists() or (out / COMPANION_DIR / COMPANION_NAME).exists():
        raise SystemExit(f"REFUSED: a seal already exists in {out} (a seal is written once)")
    # decision B4, before anything is written: the list of required paths is read from the code dir (= the commit being sealed); every path on it must exist there and be hashed (the list itself too)
    req_text = read_required(code)
    refuse_required(required_problems(req_text, lambda p: (code / p).is_file()))
    files = C.defining_files(code, data_tree=True)
    extras = [str(Path(x)) for x in (a.extra or [])]
    if REQUIRED_LIST not in extras:
        extras.append(REQUIRED_LIST)
    files.update(hash_extras(code, extras))
    fprobs = first_seal_doc_problems(files, read_first_files(code)) if any(x in files for x in FIRST_SEAL_DOCS) else []
    if fprobs:
        raise SystemExit("REFUSED (first-seal documents): " + "; ".join(fprobs))
    refuse_required(required_problems(req_text, lambda p: (code / p).is_file(), lambda p: bool(files.get(p))))
    env_rec = env_sha = None
    if getattr(a, "env_record", None):
        env_rec = json.loads(Path(a.env_record).read_text())
        eprobs = env_record_problems(env_rec)
        if eprobs:
            raise SystemExit("REFUSED (environment record): " + "; ".join(eprobs))
        env_sha = FS.sha256_file(a.env_record)
    out.mkdir(parents=True, exist_ok=True)
    if env_rec is not None and Path(a.env_record).resolve() != (out / ENV_NAME).resolve():
        shutil.copyfile(a.env_record, out / ENV_NAME)
    summary = json.loads(Path(a.summary).read_text()) if a.summary else None
    plan = build_plan(a, layout, summary)
    write_json(out / "CHECK.json", check_record(plan, a))
    if plan["problems"] or (plan["underpowered"] and not a.allow_underpowered):
        print(json.dumps({"sealed": False, "n_scenes": plan["n"], "underpowered": plan["underpowered"], "n_problem_keys": len(plan["problems"]),
                          "problems": {k: v[:3] for k, v in list(plan["problems"].items())[:10]}}))
        sys.exit(2)
    ids = plan["ids"]
    meta = FS.build_meta(ids, summary)
    write_json(out / "META.json", meta)
    lists = write_roots(out, plan, a.sset)
    # the s9 companion: its own scene ids, META.json and lists/main (= the s9 scenes)
    companion = comp_sha = None
    s9 = plan["s9"]
    if s9:
        cdir = out / COMPANION_DIR
        cmeta = FS.build_meta(s9, summary)
        write_json(cdir / "META.json", cmeta)
        cl = {"main": FS.write_lists(cdir, "main", a.sset, s9, plan["roots"]["s9"]["T0"], plan["roots"]["s9"]["T2"])}
        if (cl["main"]["T0"], cl["main"]["T2"]) != (lists["s9"]["T0"], lists["s9"]["T2"]):
            raise SystemExit("internal error: the companion's lists differ from lists/s9")
    fdig = files_digest(files)
    trees = {} if a.no_trees else digest_trees(layout, plan, a.workers)
    qd = qa_digests(layout, plan)
    command = a.command or f"bash {code}/scripts/bouchet/frz_c2_confirm.sh {code} {out}"
    sealed_at = time.strftime("%Y-%m-%dT%H:%M:%S%z") + " (cluster clock; EST = CST + 1 h)"
    common = {"sealed_at": sealed_at, "commit": commit, "underpowered": plan["underpowered"], "files": files, "files_digest": fdig, "extras": sorted(extras), "extra_abs": hash_extras_abs(a.extra_abs),
              "sset": a.sset, "summary_sha256": FS.sha256_file(a.summary) if a.summary else None, "summary_inputs_digest": (summary or {}).get("inputs_digest"), "command": command, "schema": SCHEMA}
    if s9:
        sd = {"n": len(s9), "scenes": s9, "scene_list_sha256": ids_digest(s9)}
        companion = {**common, "kind": "CONFIRM-2 SEAL2 companion for the s9 root (its `main` list = the s9 scenes)", "parent": SEAL_NAME, "parent_files_digest": fdig,
                     "n_scenes": len(s9), "underpowered": len(s9) < a.min_n, "scene_ids": sorted(s9), "scene_list_sha256": ids_digest(s9), "lists": cl, "meta_sha256": FS.sha256_file(out / COMPANION_DIR / "META.json"),
                     "trees": {k: v for k, v in trees.items() if k.startswith("s9_")}, "qa_digest": qd["qa_s9_digest"], "s9": sd, "by_recipe": by_counts(cmeta, s9, "recipe"),
                     "by_family_status": by_counts(cmeta, s9, "family_status")}
        write_json(out / COMPANION_DIR / COMPANION_NAME, companion)
        comp_sha = FS.sha256_file(out / COMPANION_DIR / COMPANION_NAME)
    s_ = {**common, "n_scenes": plan["n"], "scene_list_sha256": ids_digest(ids), "scene_ids": ids, "lists": lists, "meta_sha256": FS.sha256_file(out / "META.json"), "trees": trees, "qa_digest": qd["qa_digest"],
          "qa_rep_digest": qd["qa_rep_digest"], "qa_s9_digest": qd["qa_s9_digest"], "s9": ({"n": len(s9), "scenes": s9} if s9 else None),
          "by_recipe": by_counts(meta, ids, "recipe"), "by_family_status": by_counts(meta, ids, "family_status"),
          "s9_companion": ({"path": f"{COMPANION_DIR}/{COMPANION_NAME}", "sha256": comp_sha, "lists": cl, "meta_sha256": companion["meta_sha256"]} if s9 else None), "roots": sorted(lists),
          "env_record_sha256": env_sha, "env": ({"python": env_rec["python"], "pip_freeze_sha256": env_rec["pip_freeze_sha256"], "n_packages": len(env_rec["pip_freeze"]), "n_weight_files": len(env_rec["weights"])} if env_rec else None)}
    present, absent = files_sha_lines(files)
    (out / FILES_SHA_NAME).write_text("\n".join(present) + "\n")
    (out / ABSENT_NAME).write_text("\n".join(absent) + ("\n" if absent else ""))
    (out / FLAT_NAME).write_text("\n".join(flat_lines(s_, companion, comp_sha)) + "\n")
    write_json(out / SEAL_NAME, s_)                                                                  # LAST: a directory without SEAL2.json is not a seal
    (out / f"{SEAL_NAME}.sha256").write_text(f"{FS.sha256_file(out / SEAL_NAME)}  {SEAL_NAME}\n")
    line = {"sealed": True, "n_scenes": plan["n"], "underpowered": plan["underpowered"], "commit": commit, "scene_list_sha256": s_["scene_list_sha256"], "n_files_hashed": len(files), "roots": {k: v["n"] for k, v in lists.items()},
            "s9_companion": bool(s9), "files_digest": fdig}
    print(json.dumps(line))
    return s_


def run_lists(a) -> dict:
    layout = layout_from_args(a)
    guard_paths(a, layout)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = json.loads(Path(a.summary).read_text()) if a.summary else None
    plan = build_plan(a, layout, summary)
    write_json(out / "CHECK.json", check_record(plan, a))
    if plan["problems"] or (plan["underpowered"] and not a.allow_underpowered):
        print(json.dumps({"lists": False, "n_scenes": plan["n"], "underpowered": plan["underpowered"], "problems": {k: v[:3] for k, v in list(plan["problems"].items())[:10]}}))
        sys.exit(2)
    lists = write_roots(out, plan, a.sset)
    print(json.dumps({"lists": True, "roots": {k: v["n"] for k, v in lists.items()}}))
    return lists


def run_meta(a) -> dict:
    summary = json.loads(Path(a.summary).read_text()) if a.summary else None
    ids = read_primary(a.ids, parse_range(a.sid_range))
    meta = FS.build_meta(ids, summary)
    write_json(Path(a.out), meta)
    print(json.dumps({"meta": str(a.out), "scenes": len(meta["scenes"]), "items": len(meta["items"]), "sha256": FS.sha256_file(a.out)}))
    return meta


# ------------------------------------------------------------------------------------------------------------------------------ verification
def lists_scenes(lists_dir: Path, root: str, cap: str) -> list[str]:
    f = Path(lists_dir) / root / f"{cap}.txt"
    if not f.is_file():
        return []
    out = []
    for ln in f.read_text().splitlines():
        if ln.strip():
            parts = ln.split("\t")
            out.append(Path(parts[1]).name if len(parts) > 1 else f"<malformed line: {ln[:30]}>")
    return out


def seal_scene_problems(seal: dict, lists_dir: Path) -> list[str]:
    """The relations frozen_score.seal_problems enforces, checked for every root of the seal at once: main = scene_ids, every other root inside scene_ids, s9 = the s9 scenes.  REFUSALS of the second test (pre-registration 2.1, 8.4): a root
    that is not a registered root (there is no root `e2only`: its scenes are not run and stay sealed), a list file under the lists directory that no root of the seal owns, and a scene in ANY list file that is not among the registered
    scenes (the primary scenes and the s9 scenes): the 53 further scenes are named by no list."""
    probs = []
    ids = set(seal["scene_ids"])
    s9 = set((seal.get("s9") or {}).get("scenes", []))
    for root in seal["lists"]:
        if root not in ROOTS_REGISTERED:
            probs.append(f"root {root} is not a registered root {list(ROOTS_REGISTERED)}: its scenes are not part of this test")
        sc = set(lists_scenes(lists_dir, root, "T0"))
        if sc != set(lists_scenes(lists_dir, root, "T2")):
            probs.append(f"root {root}: T0 and T2 hold different scenes")
        if root == "main":
            if sc != ids:
                probs.append("root main: the scenes are not scene_ids")
        elif root == "s9":
            if sc != s9:
                probs.append("root s9: the scenes are not the s9 scenes of the seal")
        elif not sc <= ids:
            probs.append(f"root {root}: scenes outside scene_ids")
    ld = Path(lists_dir)
    if ld.is_dir():
        owned = {f"{r}/{c}.txt" for r in seal["lists"] for c in ("T0", "T2")}
        for f in sorted(x for x in ld.rglob("*.txt") if x.is_file()):
            rel = f.relative_to(ld).as_posix()
            if rel not in owned:
                probs.append(f"list file {rel} belongs to no root of the seal")
            names = [Path(ln.split("\t")[1]).name for ln in f.read_text().splitlines() if len(ln.split("\t")) > 1]
            bad = sorted(set(names) - ids - s9)
            if bad:
                probs.append(f"list file {rel} names scenes outside the registered lists: {bad[:5]}")
    return probs


def fs_verify(sub) -> tuple[int, str]:
    """frozen_seal.verify (unchanged) on a seal: its return code and its printed lines; an exception inside it (a malformed list line) is a failure, not a crash."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = FS.verify(sub)
    except Exception as e:      # noqa: BLE001
        return 1, f"frozen_seal.verify crashed: {type(e).__name__}: {e}"
    return rc, buf.getvalue()


def verify_seal(seal_path: Path, code: Path, require_roots=(), lists_dir: Path | None = None, meta: Path | None = None) -> list[str]:
    seal_path, code = Path(seal_path), Path(code)
    try:
        seal = json.loads(seal_path.read_text())
    except ValueError as e:
        return [f"{seal_path.name} is not valid JSON: {e}"]
    sd = seal_path.parent
    ld = Path(lists_dir) if lists_dir else sd / "lists"
    probs: list[str] = [f"missing key {k}" for k in (*CONFIRM1_KEYS, "files_digest", "extras", "roots") if k not in seal]
    if probs:
        return probs
    probs += FS.file_problems(seal, code)
    if any(x in seal["files"] for x in FIRST_SEAL_DOCS):
        probs += first_seal_doc_problems(seal["files"], read_first_files(code))
    mp = Path(meta) if meta else sd / "META.json"
    if not mp.is_file() or FS.sha256_file(mp) != seal["meta_sha256"]:
        probs.append("META.json does not hash to the sealed meta_sha256")
    for root, h in seal["lists"].items():
        for cap in ("T0", "T2"):
            f = ld / root / f"{cap}.txt"
            if not f.is_file():
                probs.append(f"list {root}/{cap}.txt missing")
            elif FS.sha256_file(f) != h[cap]:
                probs.append(f"list {root}/{cap}.txt does not hash to the sealed value")
    if ids_digest(lists_scenes(ld, "main", "T0")) != seal["scene_list_sha256"]:
        probs.append("the scenes of lists/main/T0.txt do not hash to scene_list_sha256")
    if ids_digest(seal["scene_ids"]) != seal["scene_list_sha256"]:
        probs.append("scene_ids do not hash to scene_list_sha256")
    probs += seal_scene_problems(seal, ld)
    for r in require_roots:
        if r not in seal["lists"]:
            probs.append(f"required root {r} is not in the seal")
    if files_digest(seal["files"]) != seal["files_digest"]:
        probs.append("files_digest does not match the files of the seal")
    if seal.get("env_record_sha256"):
        probs += env_verify_problems(sd / ENV_NAME, seal["env_record_sha256"])
    for rel in seal["extras"]:
        if not any(k == rel or k.startswith(rel.rstrip("/") + "/") for k in seal["files"]):
            probs.append(f"extra {rel} is not among the hashed files")
    # the flat pre-flight files must say what SEAL2.json says
    companion = None
    cinfo = seal.get("s9_companion")
    if cinfo:
        cp = sd / cinfo["path"]
        if not cp.is_file():
            probs.append("the s9 companion seal file is missing")
        else:
            if FS.sha256_file(cp) != cinfo["sha256"]:
                probs.append("the s9 companion seal does not hash to the value in SEAL2.json")
            try:
                companion = json.loads(cp.read_text())
            except ValueError as e:
                companion = None
                probs.append(f"the s9 companion seal is not valid JSON: {e}")
        if companion is not None:
            if companion.get("files_digest") != seal["files_digest"] or companion.get("files") != seal["files"]:
                probs.append("the s9 companion seal hashes different files than SEAL2.json")
            if companion.get("commit") != seal["commit"]:
                probs.append("the s9 companion seal is for a different commit")
            sub = SimpleNamespace(seal=cp, code=code, lists_dir=cp.parent / "lists", meta=cp.parent / "META.json")
            rc, text = fs_verify(sub)
            if rc != 0:
                probs.append("frozen_seal.verify fails on the s9 companion seal: " + " | ".join(text.splitlines()[:3]))
            probs += seal_scene_problems(companion, cp.parent / "lists")
            if set(companion["scene_ids"]) != set((seal.get("s9") or {}).get("scenes", [])):
                probs.append("the companion's scenes are not the s9 scenes of SEAL2.json")
    fl = sd / FLAT_NAME
    if not fl.is_file():
        probs.append(f"{FLAT_NAME} missing")
    elif fl.read_text() != "\n".join(flat_lines(seal, companion, cinfo["sha256"] if cinfo else None)) + "\n":
        probs.append(f"{FLAT_NAME} does not say what SEAL2.json says")
    present, absent = files_sha_lines(seal["files"])
    for name, want in ((FILES_SHA_NAME, "\n".join(present) + "\n"), (ABSENT_NAME, "\n".join(absent) + ("\n" if absent else ""))):
        f = sd / name
        if not f.is_file():
            probs.append(f"{name} missing")
        elif f.read_text() != want:
            probs.append(f"{name} does not say what SEAL2.json says")
    return probs


def run_verify(a) -> int:
    probs = verify_seal(a.seal, a.code, [x for x in (a.require_roots or "").split(",") if x], a.lists_dir, a.meta)
    seal = json.loads(Path(a.seal).read_text())
    sub = SimpleNamespace(seal=a.seal, code=a.code, lists_dir=a.lists_dir, meta=a.meta)
    rc, text = fs_verify(sub)                                                                   # the CONFIRM-1 verifier on this seal, unchanged
    print(text, end="")
    for p in probs:
        print("SEAL2 MISMATCH:", p)
    print("seal2 verified" if not probs and rc == 0 else f"{len(probs)} mismatches (frozen_seal.verify rc {rc})", f"({len(seal['files'])} files, {seal['n_scenes']} scenes, roots {sorted(seal['lists'])})")
    return 0 if (not probs and rc == 0) else 1


# ------------------------------------------------------------------------------------------------------------------------------ the commit guards
def sealed_paths(seals) -> set[str]:
    out: set[str] = set()
    for s in seals:
        out |= {k for k, v in json.loads(Path(s).read_text())["files"].items()}
    return out


def path_guard(seals, paths, repo: Path) -> list[str]:
    """Paths (files, or directories expanded to their files) that are hashed by any of the seals."""
    hashed = sealed_paths(seals)
    flat: list[str] = []
    for a in paths:
        p = Path(repo) / a
        flat += [str(q.relative_to(repo)) for q in sorted(p.rglob("*")) if q.is_file()] if p.is_dir() else [str(Path(a))]
    return [p for p in flat if p in hashed]


def git_blobs(repo: Path, rev: str, paths) -> dict[str, bytes | None]:
    """{path: bytes of the file at the commit, None when the commit has no such file}, from ONE `git cat-file --batch` process."""
    paths = list(paths)
    p = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input="".join(f"{rev}:{k}\n" for k in paths).encode(), capture_output=True)
    out: dict[str, bytes | None] = {}
    buf, pos = p.stdout, 0
    for k in paths:
        eol = buf.index(b"\n", pos)
        head = buf[pos:eol].decode().split()
        pos = eol + 1
        if len(head) == 3 and head[1] == "blob":
            size = int(head[2])
            out[k] = buf[pos:pos + size]
            pos += size + 1
        else:
            out[k] = None
    return out


def commit_diff(seal_path, repo: Path, rev: str, allow=()) -> dict:
    """The sealed files against a git commit: same / different / not in the commit (data/ is untracked) and the unsealed files of pipeline/ and the frz_ scripts at that commit.  For a CONFIRM-2 seal a difference in one of FIRST_SEAL_DOCS is
    not a difference when the seal holds the first seal's version of it (the deploy takes that document from c07844f3): it is listed under `first_seal_docs`."""
    sj = json.loads(Path(seal_path).read_text())
    seal = sj["files"]
    first = None
    if sj.get("schema") == SCHEMA:
        fb = git_blobs(repo, rev, [FIRST_SEAL]).get(FIRST_SEAL)
        first = json.loads(fb).get("files", {}) if fb else {}
    same, diff, absent, from_first = 0, [], [], []
    for k, blob in git_blobs(repo, rev, sorted(seal)).items():
        if blob is None:
            absent.append(k)
        elif seal[k] == hashlib.sha256(blob).hexdigest():
            same += 1
        elif k in allow:
            pass
        elif first is not None and k in FIRST_SEAL_DOCS and seal[k] == first.get(k):
            from_first.append(k)
        else:
            diff.append(k)
    names = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", rev], capture_output=True).stdout.decode().splitlines()
    unsealed = sorted(n for n in names if n not in seal and ((n.startswith("pipeline/") and Path(n).suffix in C.HASH_TREE_EXT and not any(x in Path(n).parts for x in C.SKIP_PARTS))
                                                              or (n.startswith("scripts/bouchet/") and Path(n).name.startswith("frz_") and Path(n).suffix in C.HASH_TREE_EXT)))
    return {"same": same, "different": diff, "not_in_commit": absent, "unsealed": unsealed, "first_seal_docs": from_first}


def run_check_commit(a) -> int:
    repo = Path(a.repo)
    seals = a.seal
    rc = 0
    if a.paths:
        bad = path_guard(seals, a.paths, repo)
        for p in bad:
            print("IN THE SEAL:", p)
        print(f"checked {len(a.paths)} path(s) against {len(sealed_paths(seals))} sealed files: {'REFUSED' if bad else 'none of them is sealed'}")
        rc = 1 if bad else rc
    if a.commit:
        for s in seals:
            d = commit_diff(s, repo, a.commit, a.allow or ())
            print(f"{s} vs {a.commit}: {d['same']} identical, {len(d['different'])} different, {len(d['not_in_commit'])} not in the commit, {len(d['unsealed'])} unsealed" + (f", {len(d['first_seal_docs'])} first-seal document(s) at the first seal's version: {d['first_seal_docs']}" if d["first_seal_docs"] else ""))
            for k in d["different"]:
                print("DIFFERENT:", k)
            for k in d["unsealed"]:
                print("UNSEALED:", k)
            if d["different"] or d["unsealed"]:
                rc = 1
        req = commit_required_problems(repo, a.commit, seals, getattr(a, "extra", None) or [])
        for p in req:
            print("REQUIRED PATHS:", p)
        if req:
            rc = EXIT_REQUIRED
        else:
            print(f"required paths: every path of {REQUIRED_LIST} exists at {a.commit} and is hashed by the seal")
    if not a.paths and not a.commit:
        raise SystemExit("check-commit: give --paths and / or --commit")
    return rc


# ------------------------------------------------------------------------------------------------------------------------------ the environment record (8.3: weights and packages)
ENV_SCHEMA = "c2_env/1"
ENV_NAME = "ENV_RECORD.json"
EXIT_ENV = 5                                                       # `env-record` found a weight file that differs from the first seal's record / `env-check` found a difference
WEIGHTS_RECORD = "results/frozen/model_hashes.txt"                 # the first seal's record (frozen_config.HASH_SINGLE) of the model weight files the chain's configuration names (the sealed frz_hash.sbatch, 2026-12-03)


PRIMARY_ENV = "thesis"                                             # the environment of the interpreter that runs the module (conda $P/envs/thesis); the others are named on the command line (vlm: the venv $P/envs/vlm of the Qwen server)


def read_weight_record(text: str) -> dict[str, str]:
    """{path: sha256} from the lines `<sha256>  <path>` of the first seal's weight record (`#` lines are comments)."""
    out: dict[str, str] = {}
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        h, _, p = ln.partition("  ")
        if not re.fullmatch(r"[0-9a-f]{64}", h) or not p.strip():
            raise ValueError(f"not a '<sha256>  <path>' line: {ln[:50]}")
        out[p.strip()] = h
    return out


def sha256_big(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hash_weights(paths, workers: int = 4) -> dict[str, str | None]:
    """{path: sha256, or None when the path is not a file}; the files are hashed in parallel (a weight file is gigabytes)."""
    from concurrent.futures import ThreadPoolExecutor
    paths = sorted({str(p) for p in paths})
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        return dict(zip(paths, ex.map(lambda p: sha256_big(Path(p)) if Path(p).is_file() else None, paths)))


def env_entry(freeze: str, python: str, executable: str) -> dict:
    pk = sorted({x.strip() for x in freeze.splitlines() if x.strip()})
    return {"python": python, "executable": executable, "pip_freeze": pk, "pip_freeze_sha256": hashlib.sha256("\n".join(pk).encode()).hexdigest()}


def make_env_record(weights: dict, freeze: str, python: str, extra: dict | None = None) -> dict:
    """The record: the weights and the package list and Python version of the running interpreter (also at the top level, as before) and, by NAME under "environments", of every environment of the chain: PRIMARY_ENV (the running interpreter)
    and the `extra` ones, {name: {"freeze": text, "python": version, "executable": path}} (version 6: the chain's jobs use two Python environments, thesis and vlm)."""
    rec = env_entry(freeze, python, sys.executable)
    envs = {PRIMARY_ENV: dict(rec)}
    for name, e in sorted((extra or {}).items()):
        envs[name] = env_entry(e["freeze"], e["python"], e["executable"])
    return {"schema": ENV_SCHEMA, "python": python, "pip_freeze": rec["pip_freeze"], "pip_freeze_sha256": rec["pip_freeze_sha256"], "weights": dict(sorted(weights.items())), "environments": envs}


def env_record_problems(rec: dict) -> list[str]:
    """The shape of a record: schema, a Python version, a package list that hashes to its digest, at least one weight file, every weight file found (a sha256, never None)."""
    probs = []
    if rec.get("schema") != ENV_SCHEMA:
        probs.append(f"the schema is not {ENV_SCHEMA}")
    if not rec.get("python"):
        probs.append("no Python version")
    pk = rec.get("pip_freeze")
    if not isinstance(pk, list) or not pk:
        probs.append("no package list")
    elif hashlib.sha256("\n".join(pk).encode()).hexdigest() != rec.get("pip_freeze_sha256"):
        probs.append("pip_freeze does not hash to pip_freeze_sha256")
    w = rec.get("weights")
    if not isinstance(w, dict) or not w:
        probs.append("no weight file")
    else:
        probs += [f"weight file {p} was not found when the record was made" for p, h in sorted(w.items()) if not (isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h))]
    envs = rec.get("environments")
    if envs is not None:
        if not isinstance(envs, dict) or PRIMARY_ENV not in envs:
            probs.append(f"no environments (the record must name at least {PRIMARY_ENV})")
        else:
            for name, e in sorted(envs.items()):
                q = f"environment {name}: "
                if not isinstance(e, dict):
                    probs.append(q + "not a record")
                    continue
                if not e.get("python"):
                    probs.append(q + "no Python version")
                if not e.get("executable"):
                    probs.append(q + "no executable")
                pk2 = e.get("pip_freeze")
                if not isinstance(pk2, list) or not pk2:
                    probs.append(q + "no package list")
                elif hashlib.sha256("\n".join(pk2).encode()).hexdigest() != e.get("pip_freeze_sha256"):
                    probs.append(q + "pip_freeze does not hash to pip_freeze_sha256")
            p0 = envs.get(PRIMARY_ENV) if isinstance(envs.get(PRIMARY_ENV), dict) else {}
            if p0.get("pip_freeze_sha256") != rec.get("pip_freeze_sha256") or p0.get("python") != rec.get("python"):
                probs.append(f"environment {PRIMARY_ENV} differs from the top level of the record")
    return probs


def env_differences(sealed: dict, found: dict) -> list[str]:
    """What differs between the sealed record and what is found now (records of the same shape): the Python version, the packages (missing / new), the weight files (changed / missing / new)."""
    d = []
    if sealed.get("python") != found.get("python"):
        d.append(f"python: sealed {sealed.get('python')!r}, found {found.get('python')!r}")
    a, b = set(sealed.get("pip_freeze", [])), set(found.get("pip_freeze", []))
    d += [f"package missing now: {x}" for x in sorted(a - b)] + [f"package new now: {x}" for x in sorted(b - a)]
    sw, fw = sealed.get("weights", {}), found.get("weights", {})
    d += [f"weight file changed: {p}" for p in sorted(sw) if p in fw and fw[p] != sw[p] and fw[p] is not None]
    d += [f"weight file missing now: {p}" for p in sorted(sw) if fw.get(p) is None]
    d += [f"weight file new now: {p}" for p in sorted(set(fw) - set(sw))]
    se, fe = sealed.get("environments") or {}, found.get("environments") or {}
    for name in sorted(se):
        if name == PRIMARY_ENV:
            continue                                                                                          # the running interpreter: compared above, with the top-level fields
        if name not in fe:
            d.append(f"environment {name}: not compared (not found now)")
            continue
        if se[name].get("python") != fe[name].get("python"):
            d.append(f"environment {name}: python: sealed {se[name].get('python')!r}, found {fe[name].get('python')!r}")
        a2, b2 = set(se[name].get("pip_freeze", [])), set(fe[name].get("pip_freeze", []))
        d += [f"environment {name}: package missing now: {x}" for x in sorted(a2 - b2)] + [f"environment {name}: package new now: {x}" for x in sorted(b2 - a2)]
    return d


def env_required_problems(rec: dict, names) -> list[str]:
    """The environments that the caller requires (--require-env) and the record does not name."""
    have = set(rec.get("environments") or {})
    return [f"the record names no environment {n} (it names: {', '.join(sorted(have)) or 'none'})" for n in (names or []) if n not in have]


def env_compared(sealed: dict, found: dict) -> dict:
    """What was compared, by environment name: Python versions, package counts and digests of the sealed record against what was found."""
    out = {}
    for n, s in sorted((sealed.get("environments") or {}).items()):
        f = (found.get("environments") or {}).get(n) or {}
        out[n] = {"executable": s.get("executable"), "python_sealed": s.get("python"), "python_found": f.get("python"), "n_packages_sealed": len(s.get("pip_freeze", [])), "n_packages_found": len(f.get("pip_freeze", [])),
                  "pip_freeze_sha256_sealed": s.get("pip_freeze_sha256"), "pip_freeze_sha256_found": f.get("pip_freeze_sha256")}
    return out


def env_verify_problems(path: Path, sha: str) -> list[str]:
    """The record file beside a seal against the sha256 the seal holds: present, hashes to it, well formed."""
    path = Path(path)
    if not path.is_file():
        return [f"{ENV_NAME} is missing"]
    if FS.sha256_file(path) != sha:
        return [f"{ENV_NAME} does not hash to env_record_sha256"]
    try:
        return [f"{ENV_NAME}: {p}" for p in env_record_problems(json.loads(path.read_text()))]
    except ValueError as e:
        return [f"{ENV_NAME} is not valid JSON: {e}"]


def run_freeze(cmd: str | None) -> str:
    return subprocess.run(shlex.split(cmd) if cmd else [sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True, check=True).stdout


def run_env_python(exe: str) -> tuple[str, str]:
    """(pip freeze, Python version) of ANOTHER environment: its interpreter is run, never imported."""
    fr = subprocess.run([exe, "-m", "pip", "freeze"], capture_output=True, text=True, check=True).stdout
    ver = subprocess.run([exe, "-c", "import sys; print(sys.version)"], capture_output=True, text=True, check=True).stdout
    return fr, ver.strip().replace("\n", " ")


def extra_envs(specs: dict) -> dict:
    """{name: {"freeze", "python", "executable"}} for {name: path of its python}."""
    out = {}
    for n, exe in sorted(specs.items()):
        fr, ver = run_env_python(exe)
        out[n] = {"freeze": fr, "python": ver, "executable": exe}
    return out


def files_in_dirs(dirs) -> list[str]:
    """Every regular file (a symlink to one counts) directly inside each directory, hidden files included, never below: the files of the models that the chain's configuration names (8.3, version 5)."""
    out: set[str] = set()
    for d in dirs:
        try:
            out |= {str(f) for f in Path(d).iterdir() if f.is_file()}
        except OSError:
            pass
    return sorted(out)


WEIGHT_SUFFIXES = (".safetensors", ".pt", ".pth", ".bin", ".ckpt", ".gguf", ".onnx")


def model_dirs(dirs) -> list[str]:
    """The directories among `dirs` that hold at least one weight file (a suffix of WEIGHT_SUFFIXES).  A directory that holds only a vocabulary or a list, such as the one with the development scenes' list, is not a model
    directory and is not searched: a file there that a person edits would cancel a launch for nothing."""
    return sorted(d for d in dirs if any(Path(f).suffix in WEIGHT_SUFFIXES for f in files_in_dirs([d])))


def run_env_record(a) -> int:
    """At sealing, on a compute node (8.3, version 5): the sha256 of EVERY weight file of the models that the chain's configuration names, that is every file in the model directories (the directories that hold weights) in which the first seal's record
    (results/frozen/model_hashes.txt) names files in, the package list (pip freeze) and the Python version, into one record.  Exit 5 (the sealing refuses) when a file that the first seal's record NAMES differs from it or is
    missing; a file in use that the record does not name is listed with its sha256 and size under `not_in_first_seal` and does not refuse by itself.  The gate job later compares every file of the record, and looks in the
    directories for new ones."""
    first = read_weight_record((Path(a.code) / WEIGHTS_RECORD).read_text())
    dirs = sorted({str(Path(p).parent) for p in first})
    mdirs = model_dirs(dirs)
    in_use = files_in_dirs(mdirs)
    weights = hash_weights(sorted(set(first) | set(in_use)), a.workers)
    specs: dict[str, str] = {}
    for item in a.env:
        name, sep, exe = item.partition("=")
        if not sep or not name or not exe or name == PRIMARY_ENV or name in specs:
            fail(f"--env wants NAME=PYTHON with a new name other than {PRIMARY_ENV} (the running interpreter): {item!r}", 2)
        specs[name] = exe
    try:
        extra = extra_envs(specs)
    except (OSError, subprocess.CalledProcessError) as e:
        fail(f"an environment of the chain could not be recorded: {type(e).__name__}: {e}", EXIT_ENV)
    rec = make_env_record(weights, run_freeze(a.freeze_cmd), sys.version.replace("\n", " "), extra)
    unnamed = {p: {"sha256": weights[p], "bytes": Path(p).stat().st_size} for p in in_use if p not in first}
    rec.update({"weight_dirs": mdirs, "first_seal_record": WEIGHTS_RECORD, "n_named_by_first_seal": len(first), "not_in_first_seal": unnamed})
    changed = [p for p in sorted(first) if weights.get(p) != first[p]]
    write_json(Path(a.out), rec)
    probs = env_record_problems(rec) + env_required_problems(rec, a.require_env)
    print(json.dumps({"env_record": str(a.out), "sha256": FS.sha256_file(a.out), "n_weight_files": len(weights), "n_named_by_first_seal": len(first), "not_in_first_seal": unnamed, "n_packages": len(rec["pip_freeze"]), "python": rec["python"], "environments": sorted(rec["environments"]), "differs_from_first_seal": changed, "problems": probs}))
    return EXIT_ENV if (changed or probs) else 0


GATE_SCHEMA = "c2_gate_check/1"


def run_env_check(a) -> int:
    """The comparison of 8.3, made by the gate job of the launch (scripts/bouchet/frz_c2_gate.sbatch, a compute node) before any root starts: the sealed record against what is found now (every weight file re-hashed, pip freeze,
    Python version).  One `ENV MISMATCH: ...` line per difference, then `env verified (...)` or `N environment mismatches`; exit 5 on any difference, on a missing or unusable record, on a seal that holds no record and when the
    comparison itself cannot be made (never a pass).  `--out F` writes the JSON record of what was compared and of the outcome, also on a mismatch."""
    t0 = time.time()
    seal_path = Path(a.seal)
    seal = json.loads(seal_path.read_text())
    rp = Path(a.record) if a.record else seal_path.parent / ENV_NAME
    info = {"schema": GATE_SCHEMA, "seal": str(seal_path), "seal_sha256": FS.sha256_file(seal_path), "record": str(rp), "env_record_sha256_sealed": seal.get("env_record_sha256"), "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    probs = [] if seal.get("env_record_sha256") else ["SEAL2.json holds no env_record_sha256: the seal has no record of the weights and of the environment"]
    if not probs:
        probs = env_verify_problems(rp, seal["env_record_sha256"])
    if not probs:
        try:
            rec = json.loads(rp.read_text())
            t1 = time.time()
            extra = extra_envs({n: e["executable"] for n, e in sorted((rec.get("environments") or {}).items()) if n != PRIMARY_ENV})
            found = make_env_record(hash_weights(sorted(set(rec["weights"]) | set(files_in_dirs(rec.get("weight_dirs") or []))), a.workers), run_freeze(a.freeze_cmd), sys.version.replace("\n", " "), extra)
            probs = env_required_problems(rec, getattr(a, "require_env", None)) + env_differences(rec, found)
            info.update({"n_weight_files": len(rec["weights"]), "weight_bytes": sum(Path(p).stat().st_size for p in rec["weights"] if Path(p).is_file()), "hash_seconds": round(time.time() - t1, 1), "n_weight_files_found": len(found["weights"]), "python_sealed": rec["python"], "python_found": found["python"],
                         "n_packages_sealed": len(rec["pip_freeze"]), "n_packages_found": len(found["pip_freeze"]), "pip_freeze_sha256_sealed": rec["pip_freeze_sha256"], "pip_freeze_sha256_found": found["pip_freeze_sha256"], "environments": env_compared(rec, found)})
        except Exception as e:                                                                         # a comparison that cannot be made is a failed comparison
            probs = [f"the comparison could not be made: {type(e).__name__}: {e}"]
    for p in probs:
        print("ENV MISMATCH:", p)
    print(f"env verified ({info.get('n_weight_files')} weight files, {info.get('weight_bytes')} bytes, {info.get('n_packages_found')} packages)" if not probs else f"{len(probs)} environment mismatches")
    if info.get("environments"):
        print("environments compared: " + ", ".join(sorted(info["environments"])))
    info.update({"outcome": "FAIL" if probs else "PASS", "problems": probs, "ended": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "elapsed_seconds": round(time.time() - t0, 1)})
    if getattr(a, "out", None):
        write_json(Path(a.out), info)
    return EXIT_ENV if probs else 0


def coordination_text(seal: dict, seal_sha: str | None = None) -> str:
    L = [f"## {time.strftime('%Y-%m-%d %H:%M')} (local) MAIN/confirm2 - CONFIRM-2 SEALED (SEAL2 below)",
         f"- commit {seal['commit']}; N primary plate scenes = {seal['n_scenes']}" + (" (UNDERPOWERED: N < 100)" if seal["underpowered"] else "") + f"; by recipe {seal.get('by_recipe')}; by family status {seal.get('by_family_status')}.",
         f"- scene list sha256 {seal['scene_list_sha256']}; META.json sha256 {seal['meta_sha256']}; summary sha256 {seal.get('summary_sha256')} (inputs digest {seal.get('summary_inputs_digest')}); QA digest {seal.get('qa_digest')}; repeat QA digests {seal.get('qa_rep_digest')}.",
         "- roots (scenes): " + ", ".join(f"{k} {v['n']}" for k, v in seal["lists"].items()) + "; s9 runs under the companion seal " + str((seal.get("s9_companion") or {}).get("sha256")) + ".",
         "- scan-tree digests: " + "; ".join(f"{k} {v['sha256'][:16]}... ({v['n_files']} files)" for k, v in seal.get("trees", {}).items()) + ".",
         f"- {len(seal['files'])} files hashed (files digest {seal['files_digest']}); extras {seal.get('extras')}; absolute extras {sorted((seal.get('extra_abs') or {}))}; SEAL2.json sha256 {seal_sha or '(compute it: sha256sum SEAL2.json)'}.",
         f"- the one command: `{seal['command']}`; no scene is added after this entry."]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def add_data_args(p) -> None:
    p.add_argument("--ids", type=Path, required=True, help="the primary scene list (one id per line)")
    p.add_argument("--stock-root", type=Path, required=True)
    p.add_argument("--t2-root", type=Path, required=True)
    p.add_argument("--rep-root", action="append", default=[], help="NAME=DIR of a repeat capture (rep2=..., rep3=...)")
    p.add_argument("--rep-ok", action="append", default=[], help="NAME=FILE: the scenes whose repeat passed QA (default: every primary scene)")
    p.add_argument("--var-root", type=Path, default=None, help="DIR with <variant>/<label>/<scene>")
    p.add_argument("--var-labels", default=",".join(VAR_LABELS_DEFAULT))
    p.add_argument("--qa-dir", type=Path, default=None)
    p.add_argument("--qa-rep-dir", type=Path, default=None)
    p.add_argument("--summary", type=Path, default=None)
    p.add_argument("--no-s9", action="store_true")
    p.add_argument("--sset", default="confirm")
    p.add_argument("--min-n", type=int, default=MIN_N_DEFAULT)
    p.add_argument("--allow-underpowered", action="store_true")
    p.add_argument("--allow-partial-repeats", action="store_true")
    p.add_argument("--allow-partial-variants", action="store_true")
    p.add_argument("--sid-range", default=None, help="LO:HI, e.g. 996000:998000 (scene ids outside are refused)")
    p.add_argument("--require-roots", default="")
    p.add_argument("--forbid-paths", default="", help="comma list of substrings no path may contain (the rehearsal: seal2,confirm2)")
    p.add_argument("--out", type=Path, required=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("lists")
    add_data_args(pl)
    pm = sub.add_parser("meta")
    pm.add_argument("--ids", type=Path, required=True)
    pm.add_argument("--summary", type=Path, default=None)
    pm.add_argument("--sid-range", default=None)
    pm.add_argument("--out", type=Path, required=True)
    ps = sub.add_parser("seal")
    add_data_args(ps)
    ps.add_argument("--code", type=Path, required=True)
    ps.add_argument("--commit", default=None)
    ps.add_argument("--extra", action="append", default=[])
    ps.add_argument("--extra-abs", action="append", default=[])
    ps.add_argument("--command", default=None)
    ps.add_argument("--workers", type=int, default=8)
    ps.add_argument("--no-trees", action="store_true")
    ps.add_argument("--env-record", type=Path, default=None, help="the record of `env-record` (weights, packages, Python): refused when malformed, hashed in SEAL2.json and copied beside it")
    pr = sub.add_parser("env-record")
    pr.add_argument("--code", type=Path, required=True)
    pr.add_argument("--out", type=Path, required=True)
    pr.add_argument("--workers", type=int, default=4)
    pr.add_argument("--freeze-cmd", default=None, help="a command whose output replaces `python -m pip freeze` (tests)")
    pr.add_argument("--env", action="append", default=[], metavar="NAME=PYTHON", help="another Python environment of the chain (vlm=$P/envs/vlm/bin/python): its interpreter is run for pip freeze and the version, and it is recorded by NAME")
    pr.add_argument("--require-env", action="append", default=[], metavar="NAME", help="the record must name this environment (thesis is the running interpreter) or the sealing refuses")
    pk = sub.add_parser("env-check")
    pk.add_argument("seal", type=Path)
    pk.add_argument("--record", type=Path, default=None)
    pk.add_argument("--out", type=Path, default=None, help="write the JSON record of what was compared and of the outcome (also on a mismatch)")
    pk.add_argument("--workers", type=int, default=4)
    pk.add_argument("--freeze-cmd", default=None)
    pk.add_argument("--require-env", action="append", default=[], metavar="NAME", help="the sealed record must name this environment or the check fails (the gate job requires thesis and vlm)")
    pv = sub.add_parser("verify")
    pv.add_argument("seal", type=Path)
    pv.add_argument("--code", type=Path, required=True)
    pv.add_argument("--lists-dir", type=Path, default=None)
    pv.add_argument("--meta", type=Path, default=None)
    pv.add_argument("--require-roots", default="")
    pc = sub.add_parser("check-commit")
    pc.add_argument("--seal", action="append", required=True, type=Path)
    pc.add_argument("--paths", nargs="*", default=[])
    pc.add_argument("--commit", default=None)
    pc.add_argument("--repo", type=Path, default=Path("."))
    pc.add_argument("--allow", nargs="*", default=[])
    pc.add_argument("--extra", action="append", default=[], help="a path or directory that `seal --extra` will hash in addition (the prediction of what the seal hashes needs them when no CONFIRM-2 seal is given)")
    pe = sub.add_parser("entry")
    pe.add_argument("seal", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "lists":
        run_lists(a)
    elif a.cmd == "meta":
        run_meta(a)
    elif a.cmd == "seal":
        seal(a)
    elif a.cmd == "verify":
        sys.exit(run_verify(a))
    elif a.cmd == "env-record":
        sys.exit(run_env_record(a))
    elif a.cmd == "env-check":
        sys.exit(run_env_check(a))
    elif a.cmd == "check-commit":
        sys.exit(run_check_commit(a))
    else:
        print(coordination_text(json.loads(a.seal.read_text()), FS.sha256_file(a.seal)))


if __name__ == "__main__":
    main()
