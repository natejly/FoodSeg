"""Test of scripts/bouchet/s3f_syn_fetch_b.py on a fake tree (track MAIN/s3dfit, stage 1e): refuses without a real freeze commit, fetches each finished part of block B once with the checksum of the marker,
never replaces a file, names the missing scenes, prints no value."""
from __future__ import annotations

import hashlib
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("s3f_syn_fetch_b", ROOT / "scripts" / "bouchet" / "s3f_syn_fetch_b.py")
FB = importlib.util.module_from_spec(SPEC)
sys.modules["s3f_syn_fetch_b"] = FB
SPEC.loader.exec_module(FB)


def test_fetch_b_needs_a_freeze_commit_and_checks_every_file(tmp_path, capsys):
    fc = tmp_path / "synth_cl"
    tasks = tmp_path / "tasks_B.tsv"
    tasks.write_text("sphere\t1\nbox\t2\ndisc\t3\n")
    for sc, ok in (("sphere_1", True), ("box_2", False)):
        d = fc / "B" / sc
        (d / "parts").mkdir(parents=True)
        data = f"family,seed,v\n{sc.split('_')[0]},{sc.split('_')[1]},123456.789\n".encode()
        (d / "parts" / f"{sc}.csv").write_bytes(data)
        sha = hashlib.sha256(data).hexdigest() if ok else "0" * 64
        (d / "DONE").write_text(f"rc=0 lines=2 bytes={len(data)} sha256={sha} wall_s=1 end=x host=h\n")
    (fc / "B" / "disc_3").mkdir()
    (fc / "B" / "disc_3" / "FAILED").write_text("rc=9\n")
    out = tmp_path / "out"
    common = ["--tasks", str(tasks), "--out", str(out), "--remote-root", str(fc), "--transport", "local", "--repo", str(ROOT)]
    assert FB.main(["--freeze-commit", "0123456789abcdef0123456789abcdef01234567", *common]) == 2 and not out.exists()
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    assert FB.main(["--freeze-commit", head, *common]) == 1
    text = capsys.readouterr().out
    assert "1 of 3" in text and "box_2" in text and "disc_3" in text and "123456" not in text
    assert [p.name for p in out.glob("*.csv")] == ["sphere_1.csv"]
    # a second run replaces nothing
    before = (out / "sphere_1.csv").stat().st_mtime_ns
    FB.main(["--freeze-commit", head, *common])
    assert (out / "sphere_1.csv").stat().st_mtime_ns == before
