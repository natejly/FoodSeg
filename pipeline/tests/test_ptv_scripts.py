"""scripts/bouchet/ptv_{submit,fetch}.sh and ptv.sbatch (full-plates stage 2): run in a dry mode on this machine.  `ssh` is replaced by a stub that runs the remote command line locally with the cluster's scratch
path mapped to a scratch directory, `sbatch` by a recorder; nothing leaves this machine.  What is checked: every tag goes to its own chain root, scene list, variant and array size, the smoke takes the first three
plates of the chain's list, the collector depends on the whole array, one code state per output root, nothing but the output root is written and nothing runs on the login node but shell; the fetch writes the rows, the
manifest and the cell tarball, compares sha256 and merges the manifests."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SB = REPO / "scripts/bouchet"
CLUSTER_S = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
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
    (fake / "valdev/main/lists").mkdir(parents=True)
    ids = [f"s99220{i}" for i in range(6)]
    (fake / "valdev/main/lists/T2.txt").write_text("".join(f"val\t{CLUSTER_S}/valcap/T2/scans/{i}\n" for i in ids))
    (fake / "frozen/confirm/main/lists").mkdir(parents=True)
    (fake / "frozen/confirm/main/lists/T2.txt").write_text(f"confirm\t{CLUSTER_S}/confirmcap/T2/scans/s990000\n")
    (fake / "frozen/confirm/v3b_nom/lists").mkdir(parents=True)
    (fake / "frozen/confirm/v3b_nom/lists/T2.txt").write_text(f"confirm\t{CLUSTER_S}/confirmcap/var/v3b_nom/T2/s990000\n")
    for r in (2, 3):                                                                                 # the chain roots of FROZEN1 on the validation repeat captures (development data)
        (fake / f"valrep/pipe/rep{r}/lists").mkdir(parents=True)
        (fake / f"valrep/pipe/rep{r}/lists/T2.txt").write_text("".join(f"val\t{CLUSTER_S}/valrep/rep{r}/scans/{i}\n" for i in ids))
    code = tmp_path / "code"
    for rel in ("results/valcap/val_plates_both.txt", "results/confirm/sealed/lists/main/T2.txt", "results/confirm/sealed/lists/v3b_nom/T2.txt", "results/valrep/val_plates_rep2_ok.txt", "results/valrep/val_plates_rep3_ok.txt"):
        (code / rel).parent.mkdir(parents=True, exist_ok=True)
        (code / rel).write_text("s990000\n")
    (code / "scripts/bouchet").mkdir(parents=True)
    (code / "COMMIT").write_text("c0ffee11\n")
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "FAKE_S": str(fake), "STUB_LOG_SSH": str(tmp_path / "ssh.log"), "STUB_LOG_SBATCH": str(tmp_path / "sbatch.log"), "HOME": str(tmp_path)}
    return env, fake, code, tmp_path


def submit(stub, tag, *extra, **env_extra):
    env, fake, code, tmp = stub
    return subprocess.run(["bash", str(SB / "ptv_submit.sh"), str(code), tag, *extra], capture_output=True, text=True, env={**env, **env_extra}, timeout=120)


@pytest.mark.parametrize("tag,root,scenes,variant,ns", [
    ("val", "valdev/main", "results/valcap/val_plates_both.txt", "iphone_v2", 32),
    ("s1_main", "frozen/confirm/main", "results/confirm/sealed/lists/main/T2.txt", "iphone_v2", 60),
    ("s1_v3b", "frozen/confirm/v3b_nom", "results/confirm/sealed/lists/v3b_nom/T2.txt", "v3b_nom", 60),
    ("valrep2", "valrep/pipe/rep2", "results/valrep/val_plates_rep2_ok.txt", "iphone_v2", 32),
    ("valrep3", "valrep/pipe/rep3", "results/valrep/val_plates_rep3_ok.txt", "iphone_v2", 32),
])
def test_every_tag_goes_to_its_own_chain_root_scene_list_variant_and_array_size(stub, tag, root, scenes, variant, ns):
    env, fake, code, tmp = stub
    r = submit(stub, tag)
    assert r.returncode == 0, r.stderr
    calls = (tmp / "sbatch.log").read_text().splitlines()
    assert len(calls) == 2
    run, col = calls
    assert f"--array=0-{ns - 1}" in run and f"--job-name=ptv_run_{tag}" in run and "KIND=run" in run and "--cpus-per-task=2" in run and "--mem=12G" in run and "--time=05:00:00" in run
    assert f"ROOT={fake}/{root}" in run and f"SCENES={code}/{scenes}" in run and f"VARIANT={variant}" in run and f"NSHARD={ns}" in run and f"TAG={tag}" in run and "ARM=FROZEN1,CAP=T2,POSES=arkit" in run
    assert "KIND=collect" in col and "RUN_JOB=7001" in col and "--dependency=afterany:7001" in col and f"--job-name=ptv_col_{tag}" in col and "--array" not in col
    assert r.stdout.strip() == f"tag {tag}: run array 7001 (0-{ns - 1}), collector 7002"
    jobs = (fake / "fullplates/JOBS.txt").read_text()
    assert f"tag={tag} code=c0ffee11 nshard={ns} run=7001 collect=7002" in jobs
    assert (fake / "fullplates/logs").is_dir() and (fake / "fullplates/tv" / tag).is_dir()


@pytest.mark.parametrize("tag,root", [("smoke_val", "valdev/main"), ("smoke_valrep2", "valrep/pipe/rep2"), ("smoke_valrep3", "valrep/pipe/rep3")])
def test_the_smoke_takes_the_first_three_plates_of_the_chains_list_in_three_tasks(stub, tag, root):
    env, fake, code, tmp = stub
    r = submit(stub, tag)
    assert r.returncode == 0, r.stderr
    assert (fake / f"fullplates/tv/{tag}/scenes.txt").read_text().split() == ["s992200", "s992201", "s992202"]
    run = (tmp / "sbatch.log").read_text().splitlines()[0]
    assert "--array=0-2" in run and "NSHARD=3" in run and f"SCENES={fake}/fullplates/tv/{tag}/scenes.txt" in run and f"ROOT={fake}/{root}" in run and "VARIANT=iphone_v2" in run and f"TAG={tag}" in run


def test_the_repeat_tags_never_write_into_another_tags_output_root_and_name_no_other_root(stub):
    env, fake, code, tmp = stub
    for tag in ("smoke_valrep2", "smoke_valrep3", "valrep2", "valrep3"):
        assert submit(stub, tag).returncode == 0
    calls = (tmp / "sbatch.log").read_text().splitlines()
    assert len(calls) == 8
    for call, tag in zip(calls[0::2], ("smoke_valrep2", "smoke_valrep3", "valrep2", "valrep3")):
        assert f"ROOT={fake}/valrep/pipe/rep{tag[-1]}," in call and f"/rep{5 - int(tag[-1])}" not in call
        assert "valdev" not in call and "frozen/confirm" not in call
    assert sorted(p.name for p in (fake / "fullplates/tv").iterdir()) == ["smoke_valrep2", "smoke_valrep3", "valrep2", "valrep3"]


def test_size_and_dependency_overrides_and_a_bad_tag(stub):
    env, fake, code, tmp = stub
    r = submit(stub, "val", "10", "afterok:555", MEM="16G", TL="01:00:00", CPUS="4")
    assert r.returncode == 0, r.stderr
    run = (tmp / "sbatch.log").read_text().splitlines()[0]
    assert "--array=0-9" in run and "--dependency=afterok:555" in run and "--mem=16G" in run and "--time=01:00:00" in run and "--cpus-per-task=4" in run
    r = submit(stub, "val", "4", EXTRA="--retry-errors")                                       # an infrastructure re-run: the option reaches the array tasks only
    calls = (tmp / "sbatch.log").read_text().splitlines()
    assert r.returncode == 0 and "EXTRA=--retry-errors" in calls[-2] and "EXTRA=" not in calls[-1]
    r = submit(stub, "seal2_main")
    assert r.returncode == 2 and "TAG must be" in r.stderr
    for bad in ("valrep", "valrep4", "valrep23", "smoke_valrep", "rep2"):                                   # only the exact repeat tags
        r = submit(stub, bad)
        assert r.returncode == 2 and "TAG must be" in r.stderr, bad


def test_a_second_code_state_in_one_output_root_is_refused_before_anything_is_submitted(stub):
    env, fake, code, tmp = stub
    (fake / "fullplates/tv/val").mkdir(parents=True)
    (fake / "fullplates/tv/val/CODE_COMMIT").write_text("0ldc0de1\n")
    r = submit(stub, "val")
    assert r.returncode == 3 and "fresh output root" in r.stderr
    assert not (tmp / "sbatch.log").exists()


def test_nothing_runs_on_the_login_node_but_shell_and_nothing_names_the_second_sealed_set(stub):
    env, fake, code, tmp = stub
    for tag in ("smoke_val", "val", "s1_main", "s1_v3b", "smoke_valrep2", "smoke_valrep3", "valrep2", "valrep3"):
        assert submit(stub, tag).returncode == 0
    remote = (tmp / "ssh.log").read_text()
    assert "python" not in remote
    for f in ("ptv_submit.sh", "ptv_fetch.sh", "ptv_deploy.sh", "ptv.sbatch"):
        text = (SB / f).read_text()
        assert not re.search(r"seal2|confirm2cap|s99[67]\d{3}|mirror_test_sealed|s3dfit/stage2|/s3dfit/", text), f
    sb = (SB / "ptv.sbatch").read_text()
    writes = set(re.findall(r"\$S/([A-Za-z0-9_]+)/", sb))
    assert writes == {"fullplates"}                                                                     # the only scratch area the job names
    assert "OMP_NUM_THREADS=1" in sb and "PTV_COMMIT" in sb and "#SBATCH --cpus-per-task=2" in sb and "#SBATCH --mem=12G" in sb and "--partition=day" in sb
    d = (SB / "ptv_deploy.sh").read_text()
    assert "$S/fullplates/code_$C" in d and "git archive" in d and "frozen/code_c07844f3" in d and "valdev/code_15bda3e4" in d
    assert "valrep/pcode_cf1d6bec" in d and d.count("results/valrep/val_plates_rep2_ok.txt") == 2 and d.count("results/valrep/val_plates_rep3_ok.txt") == 2      # shipped and hash-compared


@pytest.mark.parametrize("tag", ["val", "valrep2", "valrep3"])
def test_the_fetch_writes_rows_manifest_and_cell_tarball_and_merges_the_manifests(stub, tag):
    env, fake, code, tmp = stub
    tv = fake / "fullplates/tv" / tag
    (tv / "automatic/FROZEN1/val").mkdir(parents=True)
    (tv / "rows.csv").write_text("scene,v_stock\ns1,1.5\n")
    (tv / "manifest.json").write_text(json.dumps({"root_tag": tag, "rows": 1}))
    (tv / "CODE_COMMIT").write_text("c0ffee11\n")
    (tv / "automatic/FROZEN1/val/s1.json").write_text("{}")
    out, cells = tmp / "out", tmp / "cells"
    r = subprocess.run(["bash", str(SB / "ptv_fetch.sh"), tag], capture_output=True, text=True, env={**env, "PTV_OUT": str(out), "PTV_CELLS_DIR": str(cells)}, cwd=tmp, timeout=120)
    assert r.returncode == 0, r.stderr + r.stdout
    assert (out / f"tv_rows_{tag}.csv").read_text() == "scene,v_stock\ns1,1.5\n" and json.loads((out / f"manifest_{tag}.json").read_text()) == {"root_tag": tag, "rows": 1}
    assert json.loads((out / "manifest.json").read_text())["roots"] == {tag: {"root_tag": tag, "rows": 1}}
    assert (cells / f"tv_cells_{tag}.tar.gz").stat().st_size > 0 and "1 json files" in r.stdout
    (tv / "rows.csv").write_text("changed")                                                              # a remote file that differs from what was fetched cannot pass the sha256 comparison:
    broken = tmp / "bin" / "ssh"
    broken.write_text(broken.read_text().replace('exec bash -c "$cmd"', 'case "$cmd" in "cat "*) bash -c "$cmd" | head -c 3; exit 0;; esac; exec bash -c "$cmd"'))   # a truncated transfer
    r = subprocess.run(["bash", str(SB / "ptv_fetch.sh"), tag], capture_output=True, text=True, env={**env, "PTV_OUT": str(out), "PTV_CELLS_DIR": str(cells)}, cwd=tmp, timeout=120)
    assert r.returncode != 0 and "SHA256 MISMATCH" in r.stderr


def test_the_collector_job_runs_from_the_tree_named_by_COLLECT_CODE_and_the_array_from_the_code_dir(stub):
    env, fake, code, tmp = stub
    code2 = tmp / "code_collector"
    (code2 / "scripts/bouchet").mkdir(parents=True)
    (code2 / "COMMIT").write_text("beef0002\n")
    r = submit(stub, "val", COLLECT_CODE=str(code2))
    assert r.returncode == 0, r.stderr
    run, col = (tmp / "sbatch.log").read_text().splitlines()
    assert f"CODE={code}," in run and run.endswith(f"{code}/scripts/bouchet/ptv.sbatch") and "code_collector" not in run and "KIND=run" in run
    assert f"CODE={code2}," in col and col.endswith(f"{code2}/scripts/bouchet/ptv.sbatch") and "KIND=collect" in col and "--dependency=afterany:7001" in col
    assert f"SCENES={code}/results/valcap/val_plates_both.txt" in col                                  # the collector reads the run's scene list
    jobs = (fake / "fullplates/JOBS.txt").read_text()
    assert "code=c0ffee11" in jobs and "collector_code=beef0002" in jobs
    r = submit(stub, "s1_main")                                                                          # default: the collector runs from the code dir too
    assert r.returncode == 0, r.stderr
    run, col = (tmp / "sbatch.log").read_text().splitlines()[-2:]
    assert f"CODE={code}," in col and col.endswith(f"{code}/scripts/bouchet/ptv.sbatch")
    (code2 / "COMMIT").unlink()
    r = submit(stub, "s1_v3b", COLLECT_CODE=str(code2))
    assert r.returncode != 0 and len((tmp / "sbatch.log").read_text().splitlines()) == 4               # a collector tree without COMMIT: nothing is submitted
