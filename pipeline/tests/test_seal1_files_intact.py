"""R1 guard: the files of the first sealed test (CONFIRM-1) are never edited.

results/confirm/sealed/SEAL.json lists 810 files of the sealed commit c07844f3 (key "files": path -> sha256, or null for a path that did not exist when the
seal was made).  The second sealed test re-runs the first test's configuration, and its first job refuses to start unless `python -m eval.frozen_config verify
results/confirm/sealed/SEAL.json` prints "seal verified (810 files)" on the deployed code.  On 2026-12-06 two commits (4edb36ba, 9800e3df) edited 30 of these
files (test files, to make them skip on a machine without open3d, torch, scikit-learn or cv2) and nobody noticed until a deployment printed "30 mismatches".
These tests say the same thing at the next test run: any edit, deletion or addition of a sealed file fails here, and the failure names the paths.

If this test fails: do not change the test, the seal or the table of the skip conftest.  Restore the file(s) (git checkout c07844f3 -- <path>) and put the
change you wanted into a new file instead (a new test file, or the unsealed pipeline/conftest.py for machine-dependent skipping).

The two documents of the seal (docs/CONFIRM_PREREG.md has an appendix A that was added after the seal by design) are not compared in the worktree: the
deployment takes both from c07844f3, so what is checked is that this commit still holds the sealed bytes (skipped with a reason when git or the commit is absent).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SEAL = ROOT / "results" / "confirm" / "sealed" / "SEAL.json"
SEALED_COMMIT = "c07844f3"
DOCUMENTS = ("docs/CONFIRM_PREREG.md", "docs/FROZEN_CONFIG.md")                    # taken from SEALED_COMMIT by the deployment
SEAL_RECORD_SHA256 = "831732443fada0cc3724045cfa9c72e4ebc0103ab3361fc1e543c1c338ea1350"   # results/confirm/sealed/SEAL.json as committed in 7e6b2cfc
N_SEALED = 810
RESTORE = f"files of the first sealed test are never edited (R1); restore them with git checkout {SEALED_COMMIT} -- <path>"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _seal_files() -> dict:
    if not SEAL.is_file():
        pytest.skip(f"{SEAL.relative_to(ROOT).as_posix()} is not in this tree (a deployment without results/): the first seal cannot be checked here")
    return json.loads(SEAL.read_text())["files"]


def _listing(title: str, paths: list) -> str:
    shown = "\n".join(f"    {p}" for p in paths[:40])
    return f"  {title} ({len(paths)}):\n{shown}" + (f"\n    ... and {len(paths) - 40} more" if len(paths) > 40 else "")


def test_the_seal_record_is_the_committed_one():
    """Editing SEAL.json (the list or a hash) would make every other check here pass; its own hash is pinned."""
    if not SEAL.is_file():
        pytest.skip(f"{SEAL.relative_to(ROOT).as_posix()} is not in this tree (a deployment without results/)")
    got = _sha256(SEAL.read_bytes())
    assert got == SEAL_RECORD_SHA256, f"results/confirm/sealed/SEAL.json is not the committed seal record (sha256 {got}); it is never edited (R1)"
    assert len(json.loads(SEAL.read_text())["files"]) == N_SEALED


def test_every_file_of_the_first_seal_has_its_sealed_sha256():
    files = _seal_files()
    changed, missing, appeared = [], [], []
    for rel, want in sorted(files.items()):
        if rel in DOCUMENTS:
            continue
        p = ROOT / rel
        if want is None:                                                        # sealed as absent
            if p.exists():
                appeared.append(rel)
        elif not p.is_file():
            missing.append(rel)
        elif _sha256(p.read_bytes()) != want:
            changed.append(rel)
    problems = [_listing(t, ps) for t, ps in (("changed", changed), ("deleted", missing), ("present although the seal lists them as absent", appeared)) if ps]
    if problems:
        pytest.fail(f"{RESTORE}\n" + "\n".join(problems), pytrace=False)


@pytest.mark.parametrize("doc", DOCUMENTS)
def test_the_sealed_commit_still_holds_the_sealed_bytes_of_each_document(doc):
    want = _seal_files()[doc]
    try:
        run = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f"{SEALED_COMMIT}:{doc}"], capture_output=True, timeout=60)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        pytest.skip(f"git is not usable here ({type(exc).__name__}): {doc} cannot be checked against {SEALED_COMMIT}")
    if run.returncode != 0:
        pytest.skip(f"{SEALED_COMMIT} is not in this checkout (no .git, a shallow or filtered copy): {doc} cannot be checked against it")
    assert _sha256(run.stdout) == want, f"the blob {SEALED_COMMIT}:{doc} does not have the sealed sha256 {want}"
