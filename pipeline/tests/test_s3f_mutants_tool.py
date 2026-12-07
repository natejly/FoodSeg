"""Tests of the machinery of `tools.s3f_mutants` (split, resume, timeout, merge), with the test runs replaced by fakes: every old text of the mutant list occurs in its file, a rerun on the same source text skips what was
decided and an edit of a stage file starts afresh, a timeout is undecided and never a catch, a failing baseline leaves its mutants undecided and the others run, and the merge demands every mutant exactly once, all caught.
No data file is read."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3f_mutants as M  # noqa: E402


def test_every_old_text_of_the_mutant_list_occurs_and_the_list_has_the_expected_size():
    assert M.main(["--check"]) == 0
    ids = [m.id for m in M.MUTANTS]
    assert len(ids) == len(set(ids)) == 130 and all(m.tests and m.old != m.new for m in M.MUTANTS)        # 58 of stage 2a, two smoke mutants replaced by six (the gate of A3.1, per rung) and one of the shards = 64; stage 2b adds two of the do-no-harm flag (S_sil passed; a failed fit flags itself) = 66; stage 2d adds 64: the corrected shape input of the fits on SAM 3D's meshes in the runner (29), the rows and base gates of run 2 (7), the gates of run 2 (28)


@pytest.fixture
def fake(monkeypatch):
    """copy_tree copies only the files of the mutants used here; run_tests answers by what the mutated text contains and by a script of return codes."""
    calls = []

    def copy_tree(dst: Path) -> None:
        for f in {m.file for m in M.MUTANTS}:
            (dst / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(M.REPO / f, dst / f)

    def run_tests(root: Path, tests: list, timeout: int = 0):
        key = " ".join(tests)
        calls.append((key, timeout))
        if "TIMEOUT" in script and key in script["TIMEOUT"] and script["mutated"](root):
            raise M.subprocess.TimeoutExpired("pytest", timeout)
        mutated = script["mutated"](root)
        rc = script["baseline_rc"].get(key, 0) if not mutated else script["mutant_rc"].get(key, 1)
        return rc, "FAILED fake::test - assert\n1 failed"
    script = {"mutated": lambda root: False, "baseline_rc": {}, "mutant_rc": {}}
    monkeypatch.setattr(M, "copy_tree", copy_tree)
    monkeypatch.setattr(M, "run_tests", run_tests)
    return calls, script


def is_mutated(m):
    return lambda root: (root / m.file).read_text() != (M.REPO / m.file).read_text()             # the copy differs from the original in the file of THIS mutant


def test_resume_skips_decided_mutants_and_a_changed_source_text_starts_afresh(fake, tmp_path, monkeypatch):
    calls, script = fake
    a, b = M.MUTANTS[0], M.MUTANTS[1]
    script["mutated"] = lambda root: is_mutated(a)(root) or is_mutated(b)(root)
    out = tmp_path / "part.json"
    assert M.main(["--only", f"{a.id},{b.id}", "--out", str(out)]) == 0
    first = json.loads(out.read_text())
    assert first["n_caught"] == 2 and first["missed"] == [] and first["undecided"] == [] and first["fingerprint"] == M.fingerprint() and len(first["baselines"]) >= 1
    n_calls = len(calls)
    assert M.main(["--only", f"{a.id},{b.id}", "--out", str(out)]) == 0
    assert len(calls) == n_calls                                                                 # nothing is run again
    monkeypatch.setattr(M, "fingerprint", lambda: "another source text")
    assert M.main(["--only", f"{a.id}", "--out", str(out)]) == 0
    assert len(calls) > n_calls and json.loads(out.read_text())["fingerprint"] == "another source text" and [r["id"] for r in json.loads(out.read_text())["mutants"]] == [a.id]


def test_a_missed_mutant_a_timeout_and_a_failing_baseline(fake, tmp_path):
    calls, script = fake
    a = M.MUTANTS[0]
    script["mutated"] = is_mutated(a)
    script["mutant_rc"][" ".join(a.tests)] = 0                                                   # the tests still pass on the mutated text: MISSED
    out = tmp_path / "m.json"
    assert M.main(["--only", a.id, "--out", str(out)]) == 1
    r = json.loads(out.read_text())
    assert r["missed"] == [a.id] and r["n_caught"] == 0
    script["mutant_rc"][" ".join(a.tests)] = 5                                                   # no test collected: not a catch either
    out2 = tmp_path / "m2.json"
    assert M.main(["--only", a.id, "--out", str(out2)]) == 1 and json.loads(out2.read_text())["missed"] == [a.id]
    script["TIMEOUT"] = {" ".join(a.tests)}
    out3 = tmp_path / "m3.json"
    assert M.main(["--only", a.id, "--out", str(out3)]) == 1
    r3 = json.loads(out3.read_text())
    assert r3["undecided"] == [a.id] and r3["missed"] == [] and r3["n_caught"] == 0 and r3["mutants"][0]["returncode"] is None
    script2 = dict(script, TIMEOUT=set(), baseline_rc={" ".join(a.tests): 1})
    fake_script = script
    fake_script.clear()
    fake_script.update(script2)
    b = next(m for m in M.MUTANTS if m.tests != a.tests)
    fake_script["mutated"] = is_mutated(b)
    out4 = tmp_path / "m4.json"
    assert M.main(["--only", f"{a.id},{b.id}", "--out", str(out4)]) == 1                         # the baseline of a's selection fails: a is undecided, b is still judged
    r4 = json.loads(out4.read_text())
    assert r4["undecided"] == [a.id] and r4["n_caught"] == 1 and r4["baselines"][" ".join(a.tests)] == "FAIL"


def part(ids, caught=True, fp="x"):
    return {"fingerprint": fp, "baselines": {}, "mutants": [{"id": i, "caught": caught, "seconds": 1.0} for i in ids]}


def test_the_merge_demands_every_mutant_exactly_once_all_caught_one_source_text(tmp_path):
    ids = [m.id for m in M.MUTANTS]
    p1, p2 = tmp_path / "a.json", tmp_path / "b.json"
    p1.write_text(json.dumps(part(ids[:30])))
    p2.write_text(json.dumps(part(ids[30:])))
    out = tmp_path / "all.json"
    assert M.merge([p1, p2], out) == 0
    r = json.loads(out.read_text())
    assert r["n_mutants"] == len(ids) and r["n_caught"] == len(ids) and r["complete"] and [x["id"] for x in r["mutants"]] == ids and r["seconds_total"] == float(len(ids))
    p2.write_text(json.dumps(part(ids[31:])))                                                    # one missing
    assert M.merge([p1, p2], out) == 1 and json.loads(out.read_text())["missing"] == [ids[30]]
    p2.write_text(json.dumps(part(ids[29:])))                                                    # one twice
    assert M.merge([p1, p2], out) == 1 and json.loads(out.read_text())["duplicates"] == [ids[29]]
    p2.write_text(json.dumps(part(ids[30:], fp="y")))                                            # two source texts
    assert M.merge([p1, p2], out) == 1 and not json.loads(out.read_text())["complete"]
    p2.write_text(json.dumps({"fingerprint": "x", "baselines": {}, "mutants": [{"id": i, "caught": (i != ids[40]), "seconds": 1.0} for i in ids[30:]]}))   # one missed
    assert M.merge([p1, p2], out) == 1 and json.loads(out.read_text())["missed"] == [ids[40]]
    p2.write_text(json.dumps({"fingerprint": "x", "baselines": {}, "mutants": [{"id": i, "caught": (None if i == ids[41] else True), "seconds": 1.0} for i in ids[30:]]}))   # one undecided
    assert M.merge([p1, p2], out) == 1 and json.loads(out.read_text())["undecided"] == [ids[41]]
