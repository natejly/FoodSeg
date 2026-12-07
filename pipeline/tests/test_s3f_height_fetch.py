"""Test of scripts/bouchet/s3f_height_fetch.py on a fake tree (track MAIN/s3dfit, stage 1f): fetches each finished part once with the checksum of its marker, refuses a part whose checksum is wrong, never replaces a
file, names the missing scenes, prints no value, and answers 2 when the cluster does not answer."""
from __future__ import annotations

import hashlib
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("s3f_height_fetch", ROOT / "scripts" / "bouchet" / "s3f_height_fetch.py")
FH = importlib.util.module_from_spec(SPEC)
sys.modules["s3f_height_fetch"] = FH
SPEC.loader.exec_module(FH)


def test_fetch_height_checks_every_file_and_replaces_nothing(tmp_path, capsys):
    root = tmp_path / "height"
    (root / "parts").mkdir(parents=True)
    (root / "markers").mkdir()
    tasks = tmp_path / "tasks_A.tsv"
    tasks.write_text("sphere\t1\nbox\t2\ndisc\t3\ndome\t4\n")
    for sc, ok in (("sphere_1", True), ("box_2", False)):
        data = f"family,seed,v\n{sc.split('_')[0]},{sc.split('_')[1]},123456.789\n".encode()
        (root / "parts" / f"{sc}.csv").write_bytes(data)
        sha = hashlib.sha256(data).hexdigest() if ok else "0" * 64
        (root / "markers" / f"{sc}.DONE").write_text(f"rc=0 rows=1 lines=2 bytes={len(data)} sha256={sha} wall_s=1 end=x host=h\n")
    (root / "markers" / "disc_3.FAILED").write_text("rc=9\n")
    out = tmp_path / "out"
    common = ["--tasks", str(tasks), "--out", str(out), "--remote-root", str(root), "--transport", "local"]
    assert FH.main(common) == 1
    text = capsys.readouterr().out
    assert "1 of 4" in text and "box_2" in text and "disc_3" in text and "dome_4" in text and "123456" not in text
    assert [p.name for p in out.glob("*.csv")] == ["sphere_1.csv"] and not list(out.glob(".*tmp*"))
    before = (out / "sphere_1.csv").stat().st_mtime_ns
    FH.main(common)
    assert (out / "sphere_1.csv").stat().st_mtime_ns == before


def test_fetch_height_reports_a_cluster_that_does_not_answer(tmp_path, monkeypatch, capsys):
    import subprocess
    monkeypatch.setattr(FH, "remote", lambda a, cmd, timeout=300, stdout=None: subprocess.CompletedProcess([], 255, b"", b"Permission denied"))
    tasks = tmp_path / "tasks_A.tsv"
    tasks.write_text("sphere\t1\n")
    assert FH.main(["--tasks", str(tasks), "--out", str(tmp_path / "o"), "--transport", "local"]) == 2
    assert "did not answer" in capsys.readouterr().err and not (tmp_path / "o").exists()


def test_fetch_height_makes_no_login_attempt_without_the_owners_master_socket(tmp_path, monkeypatch, capsys):
    import subprocess
    calls = []

    def fake_run(argv, **kw):
        calls.append(list(argv))
        return subprocess.CompletedProcess(argv, 255, b"", b"Control socket connect: No such file or directory")
    monkeypatch.setattr(FH.subprocess, "run", fake_run)
    tasks = tmp_path / "tasks_A.tsv"
    tasks.write_text("sphere\t1\n")
    assert FH.main(["--tasks", str(tasks), "--out", str(tmp_path / "o"), "--transport", "ssh"]) == 2
    assert calls and all(c[:3] == ["ssh", "-O", "check"] for c in calls), calls          # only the local check of the master socket was run: nothing that could be a login
    assert "did not answer" in capsys.readouterr().err
