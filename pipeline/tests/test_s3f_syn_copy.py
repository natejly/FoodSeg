"""Tests of scripts/bouchet/s3f_syn_copy.py on a FAKE tree (track MAIN/s3dfit, stage 1e): a directory stands for the cluster's synth_cl folder (markers written by the tasks), a stub `sacct` prints a file, a stub submit
command records its arguments; the real ssh is not used.  Checked: the rule of note 3.8 item 4 (a part that is in parts/ is never replaced; the cluster's part goes there only when none exists; the deferral for a scene
that a local worker is still computing), one fetch per part with size and checksum, the provenance file, resubmission once, the end (sentinel killed, exit file, comparison), the stuck case, and that array B's folders
are never asked about."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("s3f_syn_copy", ROOT / "scripts" / "bouchet" / "s3f_syn_copy.py")
CP = importlib.util.module_from_spec(SPEC)
sys.modules["s3f_syn_copy"] = CP
SPEC.loader.exec_module(CP)

HEAD = "family,seed,fit,v_mesh_ml,time_s,task_s\n"


def part_text(scene: str, tag: str) -> str:
    fam, seed = scene.rsplit("_", 1)
    return HEAD + "".join(f"{fam},{seed},R{i},{100 + i}.{tag},{i}.5,9.5\n" for i in range(4))


class World:
    def __init__(self, tmp: Path, scenes=("sphere_1", "sphere_2", "box_3", "disc_4")):
        self.tmp = tmp
        self.scenes = list(scenes)
        self.res = tmp / "results"
        self.parts, self.locks = self.res / "parts", self.res / "locks"
        self.parts.mkdir(parents=True)
        self.locks.mkdir()
        self.fc = tmp / "fc" / "synth_cl"
        (self.fc / "A").mkdir(parents=True)
        (self.fc / "B" / "box_5" / "parts").mkdir(parents=True)
        (self.fc / "B" / "box_5" / "parts" / "box_5.csv").write_text("B PART MUST NEVER BE TOUCHED\n")
        (self.fc / "B" / "box_5" / "DONE").write_text("rc=0 lines=2 bytes=1 sha256=00 wall_s=1 end=x host=h\n")
        (self.res / "cluster_tasks_A.tsv").write_text("".join("%s\t%s\n" % tuple(s.rsplit("_", 1)) for s in self.scenes))
        (self.res / "cluster_tasks_B.tsv").write_text("box\t5\nellipsoid\t0\n")
        (self.res / "cluster_jobs.tsv").write_text("block\tjob_id\tarray\tsubmitted_cst\tcode_dir\tmem\ttime\tnice\tnote\n"
                                                    f"A\t1001\t0-{len(self.scenes) - 1}\tt\t/code\t4G\t08:00:00\t0\tsecond submission\n"
                                                    "B\t2001\t0-1\tt\t/code\t4G\t08:00:00\t500\tsecond submission\n"
                                                    "A\t900\t0-3\tt\t/code\t4G\t08:00:00\t0\tsuperseded: failed at once\n")
        self.stub = tmp / "stub"
        self.stub.mkdir()
        self.sacct = tmp / "sacct.txt"
        self.set_sacct({})
        (self.stub / "sacct").write_text(f"#!/bin/bash\ncat {self.sacct}\n")
        (self.stub / "sacct").chmod(0o755)
        self.submitted = tmp / "submitted.txt"
        (tmp / "submit.sh").write_text(f"#!/bin/bash\necho \"$@\" >> {self.submitted}\nn=$(wc -l < {self.submitted})\necho $((5000 + n))\n")
        self.sentinel = subprocess.Popen(["sleep", "300"])
        self.old = subprocess.Popen(["sleep", "301"])
        self.work = tmp / "work"
        self.work.mkdir()
        (self.work / "sentinel.pid").write_text(f"{self.sentinel.pid}\n")
        (tmp / "old_pids.txt").write_text(f"{self.old.pid}\n")

    def cleanup(self):
        for p in (self.sentinel, self.old):
            if p.poll() is None:
                p.kill()
            p.wait()

    def set_sacct(self, states: dict[str, str]):
        self.sacct.write_text("".join(f"{k}|{v}|00:10:00|Unknown\n" for k, v in states.items()))

    def finish(self, scene: str, tag="c", corrupt=False):
        d = self.fc / "A" / scene
        (d / "parts").mkdir(parents=True, exist_ok=True)
        data = part_text(scene, tag).encode()
        (d / "parts" / f"{scene}.csv").write_bytes(data)
        sha = "0" * 64 if corrupt else hashlib.sha256(data).hexdigest()
        n_lines = data.count(b"\n")
        (d / "DONE").write_text(f"rc=0 lines={n_lines} bytes={len(data)} sha256={sha} wall_s=100 end=2026-12-06T19:00:00-05:00 host=n1\n")

    def fail(self, scene: str):
        d = self.fc / "A" / scene
        d.mkdir(parents=True, exist_ok=True)
        (d / "FAILED").write_text("rc=9 wall_s=5 end=x host=n1\n")

    def local(self, scene: str, tag="l", age=100):
        p = self.parts / f"{scene}.csv"
        p.write_text(part_text(scene, tag))
        t = time.time() - age
        os.utime(p, (t, t))

    def args(self, *extra):
        return ["--root", str(ROOT), "--results", str(self.res), "--workdir", str(self.work), "--remote-root", str(self.fc), "--transport", "local", "--stub-bin", str(self.stub),
                "--sentinel-pid-file", str(self.work / "sentinel.pid"), "--old-pids-file", str(self.tmp / "old_pids.txt"),
                "--submit-cmd", f"bash {self.tmp}/submit.sh {{code}} {{block}} {{idx}} {{mem}} {{time}} {{nice}}", "--interval", "0", "--interval2", "0", *extra]

    def once(self, *extra):
        c = CP.Copier(CP.argparse.Namespace(**vars(parse(self.args("--once", *extra)))))
        c.recorded_log = []
        last = c.round()
        c.compare()
        return c, last

    def prov(self) -> dict[str, list[str]]:
        rows = [ln.split("\t") for ln in (self.res / "parts_provenance.tsv").read_text().splitlines()[1:]]
        return {r[0]: r for r in rows}

    def log(self) -> str:
        return (self.work / "copy.log").read_text()


def parse(argv):
    import argparse
    ap = argparse.ArgumentParser()
    for name, default in [("root", "."), ("results", ""), ("workdir", ""), ("remote_root", ""), ("transport", "ssh"), ("stub_bin", ""), ("sentinel_pid_file", ""), ("old_pids_file", ""), ("jobs_file", ""),
                          ("tasks_A", ""), ("tasks_B", ""), ("submit_cmd", ""), ("interval", 60), ("interval2", 300), ("defer_minutes", 30.0), ("det_hold_minutes", 120.0), ("max_hours", 36.0)]:
        ap.add_argument("--" + name.replace("_", "-"), dest=name, default=default, type=type(default))
    ap.add_argument("--once", action="store_true")
    return ap.parse_args(argv)


@pytest.fixture
def world(tmp_path):
    w = World(tmp_path)
    yield w
    w.cleanup()


def test_the_rule_cluster_part_only_where_no_part_exists_and_every_source_is_recorded(world):
    w = world
    w.finish("sphere_1")                           # cluster first, no local part -> put in parts/
    w.finish("sphere_2")                           # a local part exists already -> parts/ untouched
    w.local("sphere_2", tag="LOCAL")
    w.finish("box_3")                              # a local worker is still computing it (old pool worker lock, alive) -> deferred
    (w.locks / "box_3.lock").write_text("old pool worker, first wave\n")
    w.local("ellipsoid_0", tag="B")                # a block-B part of the first wave: only a provenance line
    w.set_sacct({"1001_0": "COMPLETED", "1001_1": "COMPLETED", "1001_2": "COMPLETED", "1001_3": "RUNNING", "2001_[0-1]": "RUNNING"})
    c, last = w.once()
    assert (w.parts / "sphere_1.csv").read_bytes() == (w.fc / "A" / "sphere_1" / "parts" / "sphere_1.csv").read_bytes()
    assert (w.parts / "sphere_2.csv").read_text() == part_text("sphere_2", "LOCAL")
    assert not (w.parts / "box_3.csv").exists() and "deferred" in w.log()
    assert not (w.parts / "disc_4.csv").exists()
    assert {p.name for p in w.parts.iterdir()} == {"sphere_1.csv", "sphere_2.csv", "ellipsoid_0.csv"}          # no temporary file is left
    assert {p.name for p in (w.res / "parts_cluster").iterdir()} == {"sphere_1.csv", "sphere_2.csv", "box_3.csv"}   # each finished part fetched once, B's never
    prov = w.prov()
    assert prov["sphere_1"][1:3] == ["A", "cluster"] and prov["sphere_2"][1:3] == ["A", "local"] and prov["ellipsoid_0"][1:3] == ["B", "local"]
    assert "box_3" not in prov and last["n_parts"] == 2
    # a second round fetches nothing again and adds no line
    n_lines = len((w.res / "parts_provenance.tsv").read_text().splitlines())
    c2, _ = w.once()
    assert len((w.res / "parts_provenance.tsv").read_text().splitlines()) == n_lines
    assert w.log().count("fetched sphere_1") == 1
    # the comparison covers the one block-A scene that has a local part AND a cluster part
    cmp = json.loads((w.res / "determinism" / "env_compare.json").read_text())
    assert cmp["scenes_compared"] == ["sphere_2"]
    assert "LOCAL" not in json.dumps(cmp)


def test_deferral_ends_and_the_cluster_part_is_then_read_only(world):
    w = world
    w.finish("box_3")
    (w.locks / "box_3.lock").write_text("old pool worker, first wave\n")
    w.set_sacct({"1001_2": "COMPLETED"})
    w.once()
    assert not (w.parts / "box_3.csv").exists()
    w.once("--defer-minutes", "0")
    p = w.parts / "box_3.csv"
    assert p.exists() and (p.stat().st_mode & 0o777) == 0o444 and w.prov()["box_3"][2] == "cluster" and "read-only" in w.prov()["box_3"][5]


def test_a_local_worker_that_is_gone_means_no_deferral(world):
    w = world
    w.finish("box_3")
    (w.locks / "box_3.lock").write_text("old pool worker, first wave\n")
    w.old.kill()
    w.old.wait()
    w.set_sacct({"1001_2": "COMPLETED"})
    w.once()
    assert (w.parts / "box_3.csv").exists() and w.prov()["box_3"][2] == "cluster"


def test_a_bad_transfer_is_not_used_and_a_failed_task_has_no_part(world):
    w = world
    w.finish("sphere_1", corrupt=True)             # the checksum in the marker does not match the file
    w.fail("sphere_2")
    w.set_sacct({"1001_0": "COMPLETED", "1001_1": "FAILED"})
    w.once()
    assert not (w.parts / "sphere_1.csv").exists() and not (w.res / "parts_cluster" / "sphere_1.csv").exists() and "checksum not ok" in w.log()
    assert not (w.parts / "sphere_2.csv").exists() and not (w.res / "parts_cluster" / "sphere_2.csv").exists()
    assert not [p for p in (w.res / "parts_cluster").iterdir()]                                            # no temporary file left behind


def test_a_failed_task_is_resubmitted_once_with_more_memory_or_time_where_that_was_the_cause(world):
    w = world
    w.set_sacct({"1001_0": "RUNNING", "1001_1": "OUT_OF_MEMORY", "1001_2": "TIMEOUT", "1001_3": "FAILED", "2001_0": "FAILED", "2001_1": "RUNNING"})
    w.once()
    sub = w.submitted.read_text().splitlines()
    assert sorted(sub) == sorted(["/code A 1 8G 08:00:00 0", "/code A 2 4G 20:00:00 0", "/code A 3 4G 08:00:00 0", "/code B 0 4G 08:00:00 500"])
    jobs = (w.res / "cluster_jobs.tsv").read_text()
    assert jobs.count("resubmission of task") == 4
    # the resubmissions fail again: reported, never submitted a third time
    jl = {l.split("\t")[1]: l.split("\t")[2] for l in jobs.splitlines() if "resubmission" in l}
    states = {}
    for jid, idx in jl.items():
        states[f"{jid}_{idx}"] = "FAILED"
    states["1001_0"] = "RUNNING"
    states["2001_1"] = "RUNNING"
    w.set_sacct(states)
    w.once()
    assert len(w.submitted.read_text().splitlines()) == 4
    assert w.log().count("FAILED TWICE") == 4
    w.once()                                                                                                # nothing is submitted a third time
    assert len(w.submitted.read_text().splitlines()) == 4


def test_the_run_ends_when_block_a_is_complete_kills_the_sentinel_and_writes_the_exit_file(world):
    w = world
    for sc in w.scenes:
        w.finish(sc)
    w.local("sphere_1", tag="LOCAL")
    states = {f"1001_{i}": "COMPLETED" for i in range(4)}
    states["2001_[0-1]"] = "COMPLETED"
    w.set_sacct(states)
    rc = CP.main(w.args())
    assert rc == 0
    assert w.sentinel.wait(timeout=10) is not None                                                          # killed
    assert (w.work / "BLOCK_A_COMPLETE.txt").exists() and "block A complete" in (w.work / "COPY_EXIT.txt").read_text()
    assert sorted(p.name for p in w.parts.iterdir()) == sorted(f"{s}.csv" for s in w.scenes)
    prov = w.prov()
    assert prov["sphere_1"][2] == "local" and all(prov[s][2] == "cluster" for s in ("sphere_2", "box_3", "disc_4"))
    assert (w.parts / "sphere_1.csv").read_text() == part_text("sphere_1", "LOCAL")
    assert json.loads((w.res / "determinism" / "env_compare.json").read_text())["scenes_compared"] == ["sphere_1"]


def test_stuck_when_nothing_can_deliver_the_missing_scene(world):
    w = world
    for sc in w.scenes[:3]:
        w.finish(sc)
    w.old.kill()
    w.old.wait()
    w.set_sacct({"1001_0": "COMPLETED", "1001_1": "COMPLETED", "1001_2": "COMPLETED", "1001_3": "CANCELLED by 123", "2001_[0-1]": "COMPLETED"})
    CP.main(w.args())
    exit_txt = (w.work / "COPY_EXIT.txt").read_text()
    assert "cannot be completed" in exit_txt and "disc_4" in exit_txt
    assert w.sentinel.wait(timeout=10) is not None


def test_array_b_folders_are_never_asked_about(world, monkeypatch):
    w = world
    w.finish("sphere_1")
    w.set_sacct({"1001_0": "COMPLETED", "2001_[0-1]": "RUNNING"})
    seen = []
    orig = CP.Copier.remote

    def spy(self, cmd, timeout=120, stdout=None):
        seen.append(cmd)
        return orig(self, cmd, timeout, stdout)

    monkeypatch.setattr(CP.Copier, "remote", spy)
    w.once()
    assert seen and not any("/B/" in c or "B/*" in c for c in seen)
    assert (w.fc / "B" / "box_5" / "parts" / "box_5.csv").read_text() == "B PART MUST NEVER BE TOUCHED\n"
    assert not (w.res / "parts_cluster" / "box_5.csv").exists()


def test_the_determinism_scenes_are_held_while_their_recompute_runs(tmp_path, monkeypatch):
    w = World(tmp_path, scenes=("sphere_5", "sphere_8", "box_3", "disc_4"))
    try:
        for sc in ("sphere_5", "sphere_8"):
            w.finish(sc)
        w.set_sacct({"1001_0": "COMPLETED", "1001_1": "COMPLETED", "1001_2": "RUNNING", "1001_3": "RUNNING", "2001_[0-1]": "RUNNING"})
        monkeypatch.setattr(CP.Copier, "_recompute_alive", staticmethod(lambda scene: scene == "sphere_5"))
        w.once("--defer-minutes", "0")                                    # no lock, no old worker lock: only the determinism hold applies (sphere_5)
        assert not (w.parts / "sphere_5.csv").exists() and (w.parts / "sphere_8.csv").exists()
        (w.res / "determinism").mkdir(exist_ok=True)
        (w.res / "determinism" / "compare_sphere_5.json").write_text("{}")   # the check is done: no hold any more
        w.once("--defer-minutes", "0")
        assert (w.parts / "sphere_5.csv").exists() and w.prov()["sphere_5"][2] == "cluster"
        # a hold has a limit
        w2 = World(tmp_path / "w2", scenes=("sphere_5", "box_3"))
        try:
            w2.finish("sphere_5")
            w2.set_sacct({"1001_0": "COMPLETED", "1001_1": "RUNNING", "2001_[0-1]": "RUNNING"})
            w2.once("--det-hold-minutes", "0", "--defer-minutes", "0")
            assert (w2.parts / "sphere_5.csv").exists() and (w2.parts / "sphere_5.csv").stat().st_mode & 0o777 == 0o444
        finally:
            w2.cleanup()
    finally:
        w.cleanup()
