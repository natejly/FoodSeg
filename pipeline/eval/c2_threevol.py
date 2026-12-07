"""c2_threevol: the SEALED-MODE entry point of the three-volume replay (`eval.plates_threevol`) for the second sealed plate test (CONFIRM-2; docs/CONFIRM2_PREREG.md, track MAIN/confirm2).

New file.  Nothing under foodscan/ and nothing of the 810 files of the first seal is edited, and `eval.plates_threevol` is NOT edited: its development entry point refuses the second sealed set (scene ids s996000
to s997999, the roots seal2 / confirm2cap) with no switch, exactly as before, and `python -m eval.plates_threevol ...` still does.  This module is the other door.  It copies none of the volume logic: the cells, the
shards, the cell-level input check, the forced carve + plane-closing re-run, the identity flags and the collector are the functions of `eval.plates_threevol` (and, below it, `eval.realsession_threevol`), called
unchanged.  The only thing that differs from the development run is WHAT the two guard functions of that module (`guard_scene`, `guard_path`) accept, and only for the lifetime of one call of this module (a
context manager that restores them also after an exception): instead of "nothing of the second set" they accept exactly "what the verified seal names".

    python -m eval.c2_threevol run         --seal SEAL2.json --root ROOT --name NAME --base BASE --tv-base TVBASE --variant V [--shard i --nshards n] [--retry-errors]    # cluster, CPU only
    python -m eval.c2_threevol collect     --seal SEAL2.json --root ROOT --name NAME --base BASE --tv-base TVBASE --variant V [--job-ids TEXT]                           # cluster, CPU only
    python -m eval.c2_threevol check       --seal SEAL2.json --root ROOT --name NAME --base BASE --tv-base TVBASE --variant V                                           # every refusal, no cell
    python -m eval.c2_threevol verify-rows --tv-root TV                                                                                                                  # recompute TV/tv.sha256 and compare

What the sealed entry point requires, in this order, and refuses (exit 2, nothing written) when one is not met:
 1. a SEAL2 path that parses and has the schema of the CONFIRM-1 seal (keys files, lists, scene_ids, scene_list_sha256, meta_sha256, commit);
 2. a root NAME that the seal lists with a T2 list, a sensor VARIANT of the closed set, a chain ROOT that is BASE/NAME and a TV output root that is TVBASE/NAME, the two trees (BASE, TVBASE) disjoint;
 3. a code commit (env PTV_COMMIT, set by the job script from the deployed tree's COMMIT file) that is the seal's commit;
 4. the VERIFIED seal: `eval.frozen_score.seal_problems`, the function the sealed scorer uses (every file of the seal re-hashed under the code tree, the files of pipeline/ and of the frz_ scripts that are not in the
    seal, META.json next to the seal, the root's lists T0 / T2 against the sealed list hashes, the root's scenes against the sealed scene ids);
 5. the root's lists/T2.txt, read ONCE: its bytes hash to the sealed T2 list, every scene id of it is a scene id of the seal, none is repeated; its scan directories are the only scan directories a cell may use.
From then on every scene name that reaches the driver must be a scene id of the seal and every path must be the root, the TV root or a scan directory of the sealed list; anything else raises `SealRefused`
(a subclass of the driver's own `ForbiddenScene`, so that the driver's stage loop stops instead of writing an error cell).

Outputs (below TV = TVBASE/NAME only; the chain root is only read): `TV/automatic/FROZEN1/<set>/<scene>.json` cell files, `TV/CODE_COMMIT`, and from `collect` `rows.csv`, `manifest.json` and `tv.sha256`.
`collect` refuses (exit 7) when one of the three already exists, writes the rows and the manifest, and THEN writes `tv.sha256` (the sha256 and the name of every cell file, of rows.csv, of manifest.json and of
CODE_COMMIT, in `sha256sum` format) with no way to overwrite it; `run` refuses to (re)run a cell once any of the three exists.  Whoever reads a row calls `verify_rows(TV)` / `verify-rows` first: it recomputes
every hash and also finds a cell file that is missing from the record or not on disk.
Exit codes of `collect` (decision A1 of confirm2/DECISIONS_2.md; the files are written first, as in the development collector): 0 when every row passes (`ok_all`; case ok_all) or when every failing row is of the
REGISTERED kind (`registered_identity_failure`: the plane-path rows of amendment A1 of docs/FULL_PLATES_CHAIN.md) and every cell of the root's list has a result, there is no conflict, no row with inputs not ok, no geometry
mismatch, one code commit and no chain cell outside the list (case registered_only); 6 otherwise (case flagged); the job script ends 9 when the record it checks afterwards does not verify.  `ok_all` and every other field of the
development manifest are written as the development collector writes them; the one field added for this is manifest["sealed_mode"]["exit"] ({case, code, registered_identity_failures, other_identity_failures, blocking}),
written before the three files, and the exit code is that field's `code`.
No truth is read anywhere in this file and nothing is scored.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from eval import plates_threevol as P

ARM, CAP, POSES = "FROZEN1", "T2", "arkit"                       # the cells of the replay: the frozen chain's own cells on the T2 capture (no option: the sealed scripts have no arm or capture argument)
VARIANTS = ("iphone_v2", "v3b_nom", "v3b_high")                  # the sensor variants of the sealed roots (written to every row)
REQUIRED_KEYS = ("files", "lists", "scene_ids", "scene_list_sha256", "meta_sha256", "commit")      # the schema of results/confirm/sealed/SEAL.json that this module reads
ROWS_NAME, MANIFEST_NAME, MARKER_NAME, RECORD_NAME = "rows.csv", "manifest.json", "CODE_COMMIT", "tv.sha256"
EXIT_PROBLEM, EXIT_REFUSED, EXIT_NO_RECORD, EXIT_EXISTS = 1, 2, 3, 7
EXIT_FLAGGED = P.EXIT_FLAGGED                                    # 6: a collection that is neither a clean pass nor only failures of the registered kind (files written first)
MIN_COMMIT_CHARS = 7


class SealRefused(P.ForbiddenScene):
    """The sealed entry point refuses: the seal is missing or not verified, a scene or a path is not the seal's, an output is already there.  A subclass of the driver's `ForbiddenScene`: the driver re-raises
    that class out of its stage loop (anything else becomes an error cell and the loop goes on)."""


class OutputsExist(SealRefused):
    """The rows, the manifest or the record `tv.sha256` of this root exist already: one collection per root, no way to overwrite."""


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _inside(a: Path, b: Path) -> bool:
    """a is b or lies below b (resolved paths)."""
    return a == b or b in a.parents


def _same_commit(seal_commit, env_commit) -> bool:
    """The deployed tree's commit (short or full) is the seal's (short or full): equal up to the shorter, at least MIN_COMMIT_CHARS characters each."""
    a, b = str(seal_commit or "").strip().lower(), str(env_commit or "").strip().lower()
    if len(a) < MIN_COMMIT_CHARS or len(b) < MIN_COMMIT_CHARS or not re.fullmatch(r"[0-9a-f]+", a) or not re.fullmatch(r"[0-9a-f]+", b):
        return False
    n = min(len(a), len(b))
    return a[:n] == b[:n]


# ------------------------------------------------------------------------------------------------------------------------------ the seal
def load_seal(path) -> tuple[dict, str]:
    """(seal, sha256 of the file) of a SEAL2 path: the file exists, parses, has the CONFIRM-1 schema and a usable content.  Raises SealRefused."""
    if path is None or str(path) == "":
        raise SealRefused("REFUSED: the sealed entry point needs a SEAL2 path (--seal); there is no run without a seal")
    p = Path(path)
    if not p.is_file():
        raise SealRefused(f"REFUSED: the seal {str(p)!r} does not exist (a file is required)")
    raw = p.read_bytes()
    try:
        seal = json.loads(raw)
    except ValueError as e:
        raise SealRefused(f"REFUSED: the seal {str(p)!r} is not JSON ({e})") from None
    if not isinstance(seal, dict):
        raise SealRefused(f"REFUSED: the seal {str(p)!r} is not a JSON object")
    missing = [k for k in REQUIRED_KEYS if k not in seal]
    if missing:
        raise SealRefused(f"REFUSED: the seal {str(p)!r} lacks the key(s) {missing}: it does not have the schema of the CONFIRM-1 seal")
    if not isinstance(seal["files"], dict) or not seal["files"]:
        raise SealRefused("REFUSED: the seal hashes no file ('files' must be a non-empty object)")
    if not isinstance(seal["lists"], dict) or not seal["lists"]:
        raise SealRefused("REFUSED: the seal names no list ('lists' must be a non-empty object)")
    ids = seal["scene_ids"]
    if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i for i in ids):
        raise SealRefused("REFUSED: the seal's 'scene_ids' must be a non-empty list of scene ids")
    if len(set(ids)) != len(ids):
        raise SealRefused("REFUSED: the seal's 'scene_ids' repeats a scene id")
    if not isinstance(seal["commit"], str) or not seal["commit"].strip():
        raise SealRefused("REFUSED: the seal records no commit")
    return seal, _sha256_bytes(raw)


def seal_problems(seal_path: Path, root: Path, name: str) -> list[str]:
    """Why the seal does not describe this run (empty: it does): the sealed scorer's own check, `eval.frozen_score.seal_problems` (code files, files of pipeline/ and of the frz_ scripts that are not in the
    seal, META.json next to the seal, the root's lists T0 and T2 against the sealed hashes, the root's scenes against the sealed scene ids), with the root's own lists as it reads them."""
    from eval import frozen_score as FS
    root, meta = Path(root), Path(seal_path).parent / "META.json"
    if not meta.is_file():                                                                      # the scorer's function would raise FileNotFoundError on it: a refusal here, not a traceback
        return [f"META.json is missing next to the seal ({meta})"]
    try:
        lists = {c: FS.read_list(root / "lists" / f"{c}.txt") for c in ("T0", "T2")}
    except (OSError, ValueError) as e:
        return [f"the root's lists T0 / T2 cannot be read ({e!r})"]
    try:
        return FS.seal_problems(Path(seal_path), root, meta, lists, None, name)
    except OSError as e:                                                                        # a file of the seal that cannot be read: the seal is not verified
        return [f"the seal cannot be verified ({e!r})"]


def read_sealed_list(root: Path, seal: dict, name: str) -> tuple[str, list[str], list[Path]]:
    """(sha256, scene ids, scan dirs) of ROOT/lists/T2.txt, read ONCE: the bytes must hash to the sealed T2 list of the root, every id must be an id of the seal, no id may repeat."""
    f = Path(root) / "lists" / f"{CAP}.txt"
    try:
        raw = f.read_bytes()
    except OSError as e:
        raise SealRefused(f"REFUSED: {f} cannot be read ({e!r})") from None
    h = _sha256_bytes(raw)
    want = (seal["lists"].get(name) or {}).get(CAP)
    if h != want:
        raise SealRefused(f"REFUSED: {f} does not hash to the sealed list {name}/{CAP} (file {h}, seal {want})")
    scenes: list[str] = []
    dirs: list[Path] = []
    for ln in raw.decode().splitlines():
        if not ln.strip():
            continue
        parts = ln.split("\t")
        if len(parts) < 2 or not parts[1].strip():
            raise SealRefused(f"REFUSED: a line of {f} is not '<set><TAB><scan dir>'")
        d = Path(parts[1].strip())
        scenes.append(d.name)
        dirs.append(d)
    if not scenes:
        raise SealRefused(f"REFUSED: {f} lists no scene")
    if len(set(scenes)) != len(scenes):
        raise SealRefused(f"REFUSED: {f} lists a scene twice")
    ids = set(seal["scene_ids"])
    outside = [s for s in scenes if s not in ids]
    if outside:
        raise SealRefused(f"REFUSED: {len(outside)} scene(s) of {f} are not scene ids of the seal: {outside[:5]}")
    return h, scenes, dirs


# ------------------------------------------------------------------------------------------------------------------------------ the sealed context and its guards
@dataclass(frozen=True)
class Sealed:
    """Everything the verified seal lets the replay touch: one chain root, its TV output root, its scenes and scan directories."""
    seal_path: Path
    seal_sha256: str
    seal_commit: str
    name: str
    variant: str
    root: Path
    tv_root: Path
    base: Path
    tv_base: Path
    ids: frozenset
    scenes: tuple
    scan_dirs: frozenset
    list_sha256: str
    n_files: int
    code_commit: str
    verify_text: str

    def guard_scene(self, name, where: str = "") -> None:
        """Replaces `plates_threevol.guard_scene` for the lifetime of the sealed context: only a scene id of the seal may enter."""
        if str(name) not in self.ids:
            raise SealRefused(f"REFUSED: the scene {str(name)!r}{where} is not a scene id of the seal {self.seal_path.name}; the sealed entry point never reads, re-runs or collects it")

    def guard_path(self, path, what: str = "path") -> None:
        """Replaces `plates_threevol.guard_path`: the chain root and the TV root are the two this context was opened for, a scan directory is one of the sealed T2 list, nothing else is a path the driver may use."""
        p = Path(str(path))
        if what == "chain root":
            ok = p.resolve() == self.root
        elif what == "output root":
            ok = p.resolve() == self.tv_root
        elif what == "scan directory":
            ok = p in self.scan_dirs
        else:
            ok = False
        if not ok:
            raise SealRefused(f"REFUSED: the {what} {str(path)!r} is not one the seal and the sealed roots allow ({self.name}: root {self.root}, output {self.tv_root})")


@contextlib.contextmanager
def sealed_guards(ctx: Sealed):
    """For the calls inside: the driver's two guard functions are the seal's.  Restored on exit, also after an exception (the development entry point of the same process, if any, refuses the second set again)."""
    saved = (P.guard_scene, P.guard_path)
    P.guard_scene, P.guard_path = ctx.guard_scene, ctx.guard_path
    try:
        yield ctx
    finally:
        P.guard_scene, P.guard_path = saved


def open_sealed(seal_path, root, name: str, base, tv_base, variant: str) -> Sealed:
    """All the refusals of the module, in the order of the docstring.  Nothing is written.  Raises SealRefused."""
    seal, seal_sha = load_seal(seal_path)
    seal_path = Path(seal_path)
    entry = seal["lists"].get(name)
    if not isinstance(entry, dict) or CAP not in entry:
        raise SealRefused(f"REFUSED: the seal has no {CAP} list for a root named {name!r} (roots of the seal: {sorted(seal['lists'])})")
    if variant not in VARIANTS:
        raise SealRefused(f"REFUSED: the sensor variant {variant!r} is not one of {VARIANTS}")
    base, tv_base = Path(base).resolve(), Path(tv_base).resolve()
    root_r = Path(root).resolve()
    if root_r.name != name or root_r.parent != base:
        raise SealRefused(f"REFUSED: the chain root {str(root)!r} is not {base}/{name}: only roots under the sealed output base are accepted")
    if _inside(tv_base, base) or _inside(base, tv_base):
        raise SealRefused(f"REFUSED: the output base {tv_base} and the sealed base {base} must be separate trees (the chain's results are only read)")
    tv_root = tv_base / name
    env_commit = os.environ.get("PTV_COMMIT", "").strip()
    if not env_commit:
        raise SealRefused("REFUSED: PTV_COMMIT is not set (the job script sets it from the deployed tree's COMMIT file): the code state of a sealed run must be recorded")
    if not _same_commit(seal["commit"], env_commit):
        raise SealRefused(f"REFUSED: the deployed code is commit {env_commit!r}, the seal is of commit {seal['commit']!r}")
    probs = seal_problems(seal_path, root_r, name)
    if probs:
        raise SealRefused(f"REFUSED: the seal does not verify ({len(probs)} problem(s)): " + "; ".join(probs[:6]) + (" ..." if len(probs) > 6 else ""))
    list_sha, scenes, dirs = read_sealed_list(root_r, seal, name)
    text = f"seal verified ({len(seal['files'])} files; META, lists, scene ids, commit {str(seal['commit'])[:8]}; seal sha256 {seal_sha[:16]})"
    return Sealed(seal_path, seal_sha, str(seal["commit"]), name, variant, root_r, tv_root, base, tv_base, frozenset(seal["scene_ids"]), tuple(scenes), frozenset(dirs), list_sha,
                  len(seal["files"]), env_commit, text)


# ------------------------------------------------------------------------------------------------------------------------------ tv.sha256
def record_files(tv_root) -> list[str]:
    """The names (relative to TV) the record covers: every cell file, rows.csv, manifest.json, CODE_COMMIT (those that exist), sorted."""
    root = Path(tv_root)
    names = [str(p.relative_to(root)) for p in sorted((root / "automatic").rglob("*.json")) if p.is_file()] if (root / "automatic").is_dir() else []
    names += [n for n in (ROWS_NAME, MANIFEST_NAME, MARKER_NAME) if (root / n).is_file()]
    return sorted(names)


def record_hashes(tv_root) -> dict[str, str]:
    root = Path(tv_root)
    return {n: _sha256_file(root / n) for n in record_files(root)}


def format_record(hashes: dict[str, str]) -> str:
    return "".join(f"{h}  {n}\n" for n, h in sorted(hashes.items()))


def write_record(tv_root) -> Path:
    """TV/tv.sha256 from the files as they are now (after rows.csv and manifest.json are written), created atomically and never overwritten.  Raises OutputsExist when the record exists."""
    root = Path(tv_root)
    hashes = record_hashes(root)
    for need in (ROWS_NAME, MANIFEST_NAME):
        if need not in hashes:
            raise SealRefused(f"REFUSED: {root / need} does not exist: the record is written after the rows and the manifest")
    rec = root / RECORD_NAME
    tmp = root / f"{RECORD_NAME}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        f.write(format_record(hashes))
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp, rec)                                                                       # fails when the record exists: no second record, no overwrite
    except FileExistsError:
        raise OutputsExist(f"REFUSED: {rec} exists already (one record per root, written before any scorer reads a row)") from None
    finally:
        tmp.unlink(missing_ok=True)
    return rec


def parse_record(text: str) -> tuple[dict[str, str], list[str]]:
    """({name: sha256}, problems) of a record in `sha256sum` format; a malformed line, a repeated name and a name that is not a plain relative path are problems."""
    out: dict[str, str] = {}
    probs: list[str] = []
    for i, ln in enumerate(text.splitlines(), 1):
        m = re.fullmatch(r"([0-9a-f]{64})  (\S+)", ln)
        if not m:
            probs.append(f"line {i} of {RECORD_NAME} is not '<sha256>  <name>'")
            continue
        h, n = m.groups()
        parts = Path(n).parts
        if Path(n).is_absolute() or ".." in parts or n.startswith("./"):
            probs.append(f"line {i}: the name {n!r} is not a plain relative path")
            continue
        if n in out:
            probs.append(f"line {i}: the name {n!r} is listed twice")
            continue
        out[n] = h
    return out, probs


def verify_rows(tv_root) -> list[str]:
    """Why the files of TV are not the ones the record names (empty: they are): the record is missing or malformed, a recorded file is missing or hashes differently, a cell file or rows.csv / manifest.json
    exists that the record does not name, the record does not cover rows.csv or manifest.json."""
    root = Path(tv_root)
    rec = root / RECORD_NAME
    if not rec.is_file():
        return [f"{rec} does not exist (the collector writes it before any scorer reads a row)"]
    want, probs = parse_record(rec.read_text())
    for need in (ROWS_NAME, MANIFEST_NAME):
        if need not in want:
            probs.append(f"the record does not cover {need}")
    for n, h in sorted(want.items()):
        f = root / n
        if not f.is_file():
            probs.append(f"{n}: recorded but not on disk")
        elif _sha256_file(f) != h:
            probs.append(f"{n}: does not hash to the record")
    for n in record_files(root):
        if n not in want:
            probs.append(f"{n}: on disk but not in the record")
    return probs


# ------------------------------------------------------------------------------------------------------------------------------ the exit code of `collect` (decision A1)
A1_RTOL, A1_ATOL = 1e-6, 1e-12                                   # the chain's volume equals the envelope to this relative tolerance, plus the floor for exact zeros: fullplates_chain.ID_RTOL / ID_ATOL (a test pins the equality)


def registered_identity_failure(row: dict) -> bool:
    """True for a row that fails the collector's identity (identity_pass False) and is of the kind that amendment A1 of docs/FULL_PLATES_CHAIN.md registers, on the plane path: the plate's gate chose plane closing, the
    replay stored no plane-closing volume (v_plane empty) because the item's envelope is not above 0 (v_env finite and <= 0, exactly 0 counts), and the chain's own volume is that envelope (v_stock equal to v_env to
    A1_RTOL, plus A1_ATOL for exact zeros).  It is the plane-path part of the stage-2 verdict that passes an A1 row (`fullplates_chain.row_verdict`; a test compares the two on the rows of the development roots): row and
    cell status ok, inputs ok, no conflict between the wrapper's and the collector's identity, the chain's volume and the forced carve volume finite.  A key the row does not have counts as empty or false.  On the carve path an A1
    row passes the collector's own identity (the 8 + 8 carve-path A1 rows of the first test's roots all pass), so it is no failure at all; a failing carve-path row is of another kind."""
    if row.get("identity_pass"):
        return False
    v_plane, v_env, v_stock, v_carve = (P._num(row.get(k)) for k in ("v_plane", "v_env", "v_stock", "v_carve"))
    return bool(row.get("gate_path") == "plane" and v_plane is None and v_env is not None and v_env <= 0.0 and v_stock is not None and v_carve is not None
                and abs(v_stock - v_env) <= A1_RTOL * max(abs(v_stock), abs(v_env)) + A1_ATOL
                and row.get("row_status") == "ok" and row.get("cell_status") == "ok" and row.get("inputs_ok") and not row.get("identity_conflict"))


def exit_decision(rows: list[dict], man: dict) -> dict:
    """Decision A1 of confirm2/DECISIONS_2.md: the exit code of `collect` and the record of it, from the rows and the manifest the development collector gave.  Exit 0 when nothing blocks and either `ok_all` holds
    (case ok_all) or ok_all fails only because of failing rows of the registered kind (case registered_only, at least one such row); exit 6 (case flagged) otherwise.  `blocking` names every condition that does not hold:
    the root has no cell; a cell has no result (missing, error, or a skip because the chain's file is absent or for another reason; a skip the chain itself caused is a result); the rows are not one per kept chain item;
    a failing row of another kind; a conflict between the wrapper's and the collector's identity; a row with inputs not ok; a geometry mismatch (the development collector keeps this one informational, here it blocks also
    where ok_all holds); more than one code commit; a chain cell the root's list does not name; and, if nothing above explains an ok_all that is False, `ok_all_false_for_an_unlisted_reason` (never exit 0 on an unexplained flag)."""
    registered = sum(1 for r in rows if registered_identity_failure(r))
    other = sum(1 for r in rows if not r.get("identity_pass")) - registered
    states = man["cells_by_state"]
    checks = (("no_cells", not man["cells_expected"]),
              ("cell_without_result", bool(man["cells_failed"] or states.get("skipped_chain_absent") or states.get("skipped_other"))),
              ("rows_differ_from_the_chains_items", man["rows"] != man["rows_expected_from_chain"]),
              ("identity_failure_not_registered", other > 0),
              ("identity_conflict", man["rows_identity_conflict"] > 0),
              ("inputs_not_ok", man["rows_inputs_not_ok"] > 0),
              ("geometry_mismatch", man["rows_geom_unequal"] > 0),
              ("several_code_commits", len(man["code_commits"]) > 1),
              ("chain_cells_not_in_the_list", man["chain_units_not_requested"] > 0))
    blocking = [name for name, hit in checks if hit]
    if not blocking and not man["ok_all"] and not registered:
        blocking.append("ok_all_false_for_an_unlisted_reason")
    case = "flagged" if blocking else "ok_all" if man["ok_all"] else "registered_only"
    return {"case": case, "code": EXIT_FLAGGED if blocking else 0, "registered_identity_failures": registered, "other_identity_failures": other, "blocking": blocking}


# ------------------------------------------------------------------------------------------------------------------------------ the two entry points
def outputs_present(tv_root) -> list[str]:
    root = Path(tv_root)
    return [n for n in (ROWS_NAME, MANIFEST_NAME, RECORD_NAME) if (root / n).exists()]


def run_sealed(ctx: Sealed, shard: int = 0, nshards: int = 1, retry_errors: bool = False) -> dict:
    """The cells of one shard: `plates_threevol.stage_run` under the seal's guards.  Refused once the rows of this root are collected."""
    present = outputs_present(ctx.tv_root)
    if present:
        raise OutputsExist(f"REFUSED: {ctx.tv_root} holds {present}: the rows are collected, no cell may be (re)run")
    with sealed_guards(ctx):
        return P.stage_run(ctx.root, ARM, CAP, list(ctx.scenes), ctx.tv_root, POSES, shard, nshards, retry_errors, commit=ctx.code_commit)


def collect_sealed(ctx: Sealed, job_ids: str = "") -> tuple[list[dict], dict]:
    """`plates_threevol.collect` under the seal's guards, then rows.csv and manifest.json (with the exit decision of decision A1 in manifest["sealed_mode"]["exit"]), THEN tv.sha256.  Refused when any of the three exists."""
    present = outputs_present(ctx.tv_root)
    if present:
        raise OutputsExist(f"REFUSED: {ctx.tv_root} holds {present} already: one collection per root (a re-collection after an infrastructure re-run needs the first outputs moved aside by the operator, logged beforehand)")
    with sealed_guards(ctx):
        rows, man = P.collect(ctx.root, ARM, CAP, ctx.tv_root, ctx.name, ctx.variant, list(ctx.scenes), job_ids, ctx.verify_text)
    man["sealed_mode"] = {"seal": ctx.seal_path.name, "seal_sha256": ctx.seal_sha256, "seal_commit": ctx.seal_commit, "list_sha256": ctx.list_sha256, "root_name": ctx.name, "scenes_in_seal": len(ctx.ids),
                          "record": RECORD_NAME, "exit": exit_decision(rows, man)}
    P.write_outputs(rows, man, ctx.tv_root / ROWS_NAME, ctx.tv_root / MANIFEST_NAME)
    write_record(ctx.tv_root)
    return rows, man


# ------------------------------------------------------------------------------------------------------------------------------ CLI
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    def sealed_args(p):
        p.add_argument("--seal", type=Path, required=True, help="SEAL2.json (verified first)")
        p.add_argument("--root", type=Path, required=True, help="the chain's run root, BASE/NAME (only read)")
        p.add_argument("--name", required=True, help="the root's name in the seal (main, rep2, rep3, v3b_nom, v3b_high)")
        p.add_argument("--base", type=Path, required=True, help="the sealed output base that holds the chain roots")
        p.add_argument("--tv-base", type=Path, required=True, help="the base of the replay's outputs (a tree separate from --base); the output root is TVBASE/NAME")
        p.add_argument("--variant", required=True, help="sensor variant written to every row: " + ", ".join(VARIANTS))

    r = sub.add_parser("run")
    sealed_args(r)
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--nshards", type=int, default=1)
    r.add_argument("--retry-errors", action="store_true", help="redo error cells (an infrastructure re-run, logged beforehand)")
    c = sub.add_parser("collect")
    sealed_args(c)
    c.add_argument("--job-ids", default="", help="free text recorded in the manifest (the Slurm job ids)")
    k = sub.add_parser("check")
    sealed_args(k)
    v = sub.add_parser("verify-rows")
    v.add_argument("--tv-root", type=Path, required=True)
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    try:
        if a.cmd == "verify-rows":
            probs = verify_rows(a.tv_root)
            for p in probs:
                print("TV MISMATCH:", p)
            files = record_files(a.tv_root)
            print(f"tv.sha256 verified ({len(files)} files)" if not probs else f"{len(probs)} problem(s)")
            return 0 if not probs else (EXIT_NO_RECORD if not (Path(a.tv_root) / RECORD_NAME).is_file() else EXIT_PROBLEM)
        ctx = open_sealed(a.seal, a.root, a.name, a.base, a.tv_base, a.variant)
        print(f"c2tv: {ctx.verify_text}; root {ctx.name}: {len(ctx.scenes)} scenes, variant {ctx.variant}, output {ctx.tv_root}", flush=True)
        if a.cmd == "check":
            return 0
        if a.cmd == "run":
            run_sealed(ctx, a.shard, a.nshards, a.retry_errors)
            return 0
        rows, man = collect_sealed(ctx, a.job_ids)
        ex = man["sealed_mode"]["exit"]
        print(f"c2tv collect {ctx.name}: cells {man['cells_expected']} states {man['cells_by_state']}; rows {man['rows']} of {man['rows_expected_from_chain']} expected; identity pass {man['rows_identity_pass']}, "
              f"fail {man['rows_identity_fail']} ({ex['registered_identity_failures']} of the registered kind, {ex['other_identity_failures']} other); conflicts {man['rows_identity_conflict']}; ok_all {man['ok_all']}; "
              f"exit {ex['code']} ({ex['case']}{': ' + ', '.join(ex['blocking']) if ex['blocking'] else ''}); {RECORD_NAME} written", flush=True)
        return ex["code"]
    except OutputsExist as e:
        print(str(e), file=sys.stderr)
        return EXIT_EXISTS
    except SealRefused as e:
        print(str(e), file=sys.stderr)
        return EXIT_REFUSED


if __name__ == "__main__":
    sys.exit(main())
