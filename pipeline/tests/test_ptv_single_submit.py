"""scripts/bouchet/ptv_single_submit.sh (the replay on the 51 single-food DEVELOPMENT scenes): run in a dry mode on this machine.  `ssh` is replaced by a stub that runs the remote command line locally with the cluster's
scratch path mapped to a scratch directory, `sbatch` by a recorder; nothing leaves this machine.  What is checked: each arm goes to the single-food chain root with its own capture, the scene list is exactly the 51
development ids (the smoke: two of them), any other id (a held-out id of the same block, an id of the second sealed set's range, a malformed one) is refused before any call, the chain's list on the cluster must be exactly
the 51, the collector depends on the whole array, one code state per output root, no call without a socket, and nothing but the output root is written and nothing runs on the login node but shell and sbatch."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts/bouchet/ptv_single_submit.sh"
CLUSTER_S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
DEV = (REPO / "results/mf3d/arms/dev_sids.txt").read_text().split()
NOT_DEV = [f"s998{n:03d}" for n in range(79) if f"s998{n:03d}" not in DEV]            # the held-out and dead ids of the set's block: used only as ids that must be REFUSED
SSH_STUB = """#!/bin/bash
cmd="${@: -1}"
echo "$cmd" >> "$STUB_LOG_SSH"
cmd="${cmd//\\/nfs\\/roberts\\/scratch\\/cpsc4900\\/cpsc4900_njl36/$FAKE_S}"
exec bash -c "$cmd"
"""
SBATCH_STUB = """#!/bin/bash
echo "sbatch $*" >> "$STUB_LOG_SBATCH"
n=$(wc -l < "$STUB_LOG_SBATCH"); echo $((7000 + n))
"""


@pytest.fixture
def stub(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    for name, body in (("ssh", SSH_STUB), ("sbatch", SBATCH_STUB)):
        (bin_ / name).write_text(body)
        (bin_ / name).chmod(0o755)
    fake = tmp_path / "scratch"
    (fake / "mf3d/arms/main/lists").mkdir(parents=True)
    for cap in ("T0", "T2"):
        (fake / f"mf3d/arms/main/lists/{cap}.txt").write_text("".join(f"easy\t{CLUSTER_S}/mf3d/{cap}/scans/{i}\n" for i in DEV))
    code = tmp_path / "code"
    (code / "scripts/bouchet").mkdir(parents=True)
    (code / "scripts/bouchet/ptv.sbatch").write_text("#!/bin/bash\n")
    (code / "COMMIT").write_text("c0ffee11\n")
    (tmp_path / ".ssh/cm").mkdir(parents=True)
    (tmp_path / ".ssh/cm/sock").write_text("")
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "FAKE_S": str(fake), "STUB_LOG_SSH": str(tmp_path / "ssh.log"), "STUB_LOG_SBATCH": str(tmp_path / "sbatch.log"), "HOME": str(tmp_path)}
    return env, fake, code, tmp_path


def submit(stub, arm, mode, *extra, **env_extra):
    env, fake, code, tmp = stub
    return subprocess.run(["bash", str(SCRIPT), str(code), arm, mode, *extra], capture_output=True, text=True, env={**env, **env_extra}, timeout=120)


def calls(tmp, name):
    p = tmp / name
    return p.read_text().splitlines() if p.exists() else []


def tree(root: Path):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*"))


def test_the_development_list_is_the_51_scenes_of_the_benchmark():
    assert len(DEV) == 51 and len(set(DEV)) == 51 and all(s.startswith("s998") for s in DEV)
    assert NOT_DEV and not set(NOT_DEV) & set(DEV)


@pytest.mark.parametrize("arm,cap", [("FROZEN1", "T2"), ("BASE", "T0"), ("SEG", "T0"), ("CAP", "T2")])
def test_full_goes_to_the_single_food_root_with_the_arm_its_capture_and_the_51_ids(stub, arm, cap):
    env, fake, code, tmp = stub
    r = submit(stub, arm, "full")
    assert r.returncode == 0, r.stderr
    tag = f"single_{arm.lower()}"
    sb = calls(tmp, "sbatch.log")
    assert len(sb) == 2
    run, col = sb
    assert "KIND=run" in run and f"--array=0-16" in run and "NSHARD=17" in run and f"TAG={tag}" in run
    assert f"ROOT={fake}/mf3d/arms/main," in run and f"ARM={arm},CAP={cap},POSES=arkit" in run and "VARIANT=iphone_v2" in run
    assert f"SCENES={fake}/fullplates/tv/{tag}/scenes.txt" in run and f"--job-name=ptv_run_{tag}" in run
    assert "KIND=collect" in col and "RUN_JOB=7001" in col and "--dependency=afterany:7001" in col and f"--job-name=ptv_col_{tag}" in col and f"TAG={tag}" in col
    assert (fake / f"fullplates/tv/{tag}/scenes.txt").read_text().split() == DEV
    jobs = (fake / "fullplates/JOBS.txt").read_text()
    assert f"tag={tag} mode=full arm={arm} cap={cap} scenes=51 code=c0ffee11 nshard=17 run=7001 collect=7002" in jobs
    assert r.stdout.strip() == f"tag {tag}: run array 7001 (0-16), collector 7002"


def test_the_smoke_takes_two_development_scenes_in_two_tasks_and_both_gate_branches(stub):
    env, fake, code, tmp = stub
    for arm in ("FROZEN1", "BASE"):
        r = submit(stub, arm, "smoke")
        assert r.returncode == 0, r.stderr
        tag = f"smoke_single_{arm.lower()}"
        assert (fake / f"fullplates/tv/{tag}/scenes.txt").read_text().split() == ["s998027", "s998046"]
        run = [c for c in calls(tmp, "sbatch.log") if f"TAG={tag}" in c and "KIND=run" in c][0]
        assert "--array=0-1" in run and "NSHARD=2" in run and f"SCENES={fake}/fullplates/tv/{tag}/scenes.txt" in run
    assert {"s998027", "s998046"} <= set(DEV)


def test_size_overrides_and_a_smoke_scene_override_inside_the_51(stub):
    env, fake, code, tmp = stub
    r = submit(stub, "FROZEN1", "full", "51", "afterok:123", MEM="8G", TL="00:45:00", CPUS="1")
    assert r.returncode == 0, r.stderr
    run = calls(tmp, "sbatch.log")[0]
    assert "--array=0-50" in run and "NSHARD=51" in run and "--dependency=afterok:123" in run and "--mem=8G" in run and "--time=00:45:00" in run and "--cpus-per-task=1" in run
    r = submit(stub, "BASE", "smoke", SMOKE_SCENES=f"{DEV[0]} {DEV[1]} {DEV[2]}")
    assert r.returncode == 0, r.stderr
    assert (fake / "fullplates/tv/smoke_single_base/scenes.txt").read_text().split() == DEV[:3]


@pytest.mark.parametrize("bad", [NOT_DEV[0], NOT_DEV[-1], "s996500", "s997999", "s99802", "x998027"])
def test_a_scene_outside_the_51_is_refused_before_any_call(stub, bad):
    env, fake, code, tmp = stub
    r = submit(stub, "FROZEN1", "smoke", SMOKE_SCENES=f"s998027 {bad}")
    assert r.returncode == 2 and "REFUSED" in r.stderr
    assert calls(tmp, "ssh.log") == [] and calls(tmp, "sbatch.log") == []
    assert not (fake / "fullplates").exists()


def test_the_chains_list_must_hold_exactly_the_51_before_anything_is_submitted(stub):
    env, fake, code, tmp = stub
    with open(fake / "mf3d/arms/main/lists/T2.txt", "a") as f:
        f.write(f"easy\t{CLUSTER_S}/mf3d/T2/scans/{NOT_DEV[0]}\n")
    r = submit(stub, "FROZEN1", "full")
    assert r.returncode == 3 and "not exactly the 51 development scenes" in r.stderr
    assert calls(tmp, "sbatch.log") == []
    r = submit(stub, "BASE", "full")                                   # the T0 list is untouched: the other arm still goes through
    assert r.returncode == 0, r.stderr
    (fake / "mf3d/arms/main/lists/T0.txt").write_text("".join(f"easy\t{CLUSTER_S}/mf3d/T0/scans/{i}\n" for i in DEV[:-1]))
    r = submit(stub, "SEG", "full")                                    # a list with a scene missing is refused as well
    assert r.returncode == 3 and "not exactly the 51" in r.stderr


def test_no_call_without_a_socket_and_bad_arguments_are_refused(stub):
    env, fake, code, tmp = stub
    for bad in (("NAM8", "full"), ("GTM_T2", "full"), ("ORN_T0", "smoke"), ("FROZEN1", "everything")):
        r = submit(stub, *bad)
        assert r.returncode == 2, bad
    for ns in ("0", "52", "x"):
        assert submit(stub, "FROZEN1", "full", ns).returncode == 2
    assert submit(stub, "FROZEN1", "smoke", "3").returncode == 2        # more tasks than the two smoke scenes
    assert calls(tmp, "ssh.log") == []
    (tmp / ".ssh/cm/sock").unlink()
    r = submit(stub, "FROZEN1", "full")
    assert r.returncode == 4 and "no ssh socket" in r.stderr
    assert calls(tmp, "ssh.log") == []


def test_a_second_code_state_in_one_output_root_is_refused_before_anything_is_submitted(stub):
    env, fake, code, tmp = stub
    (fake / "fullplates/tv/single_frozen1").mkdir(parents=True)
    (fake / "fullplates/tv/single_frozen1/CODE_COMMIT").write_text("0ldc0de1\n")
    r = submit(stub, "FROZEN1", "full")
    assert r.returncode == 3 and "use a fresh output root" in r.stderr
    assert calls(tmp, "sbatch.log") == []
    (fake / "fullplates/tv/single_frozen1/CODE_COMMIT").write_text("c0ffee11\n")
    assert submit(stub, "FROZEN1", "full").returncode == 0


def test_only_the_output_root_is_written_and_nothing_runs_on_the_login_node_but_shell_and_sbatch(stub):
    env, fake, code, tmp = stub
    before = tree(fake / "mf3d")
    assert submit(stub, "FROZEN1", "full").returncode == 0 and submit(stub, "BASE", "smoke").returncode == 0
    assert tree(fake / "mf3d") == before                                # the chain root is only read
    assert sorted(p.name for p in (fake / "fullplates").iterdir()) == ["JOBS.txt", "logs", "tv"]
    assert sorted(p.name for p in (fake / "fullplates/tv").iterdir()) == ["single_frozen1", "smoke_single_base"]
    remote = "\n".join(calls(tmp, "ssh.log"))
    for word in ("python", "rm ", "rm\t", "mv ", "scancel", "chmod", "ln -s", "> $S/frozen", "frozen2", "s3dfit"):
        assert word not in remote, word
    text = SCRIPT.read_text()
    for name in ("seal2", "confirm2cap", "mirror_test_sealed", "voldial/test", "s3deasy/test_", "mirror_seal2"):
        assert name not in text, name
