"""scripts/real_session/run_session.sh end to end against a FAKE cluster (no ssh, no Slurm): the ssh form is replaced by a stub that runs the remote command locally (RS_SSH), the scratch tree is a
temporary directory (RS_REMOTE_S), sbatch / squeue are stubs, the deploy is a stand-in (RS_DEPLOY).  What is tested is the script: sheet errors stop it, the early upload copies finished scans once, the
two gates refuse a real session (exit 5 / 6), a rehearsal reports them, the chain is submitted in the right order, a restart does not resubmit a running chain but resubmits a dead one, the sheets
cannot change after the pipeline was submitted (exit 9), and a finished chain is fetched and scored.  The real cluster path is the rehearsal on the two real scans (docs/REAL_SESSION_RUN.md)."""
from __future__ import annotations

import csv
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_sheet as R  # noqa: E402
from test_realsession_driver import _frozen_all_arm  # noqa: E402
from test_realsession_score import _write, synthetic_session  # noqa: E402
from test_realsession_subsample import make_scan, tree_hash  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "real_session" / "run_session.sh"
D2, D1 = "REALSESSION-PART2-DECISION:", "REALSESSION-PART1-SCORING-STARTS"

pytestmark = pytest.mark.skipif(shutil.which("rsync") is None or not SCRIPT.exists(), reason="rsync or the script is not available")


def _exe(path: Path, text: str) -> Path:
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


class Fake:
    """A fake cluster and a session folder."""

    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.S = tmp / "S"
        self.state = tmp / "state"
        self.bin = tmp / "bin"
        for d in (self.S, self.state, self.bin):
            d.mkdir()
        _exe(self.bin / "sbatch", '#!/bin/bash\nn=$(cat "$FAKE_STATE/counter" 2>/dev/null || echo 1000); n=$((n+1)); echo $n > "$FAKE_STATE/counter"\n'
                                  'echo "$n STAGE=${STAGE:-} MODE=${MODE:-} CAPS=${CAPS:-} $*" >> "$FAKE_STATE/sbatch.log"\necho $n\n')
        _exe(self.bin / "squeue", '#!/bin/bash\ncat "$FAKE_STATE/squeue" 2>/dev/null\nexit 0\n')
        _exe(tmp / "fake_ssh", f'#!/bin/bash\nexport PATH={self.bin}:$PATH FAKE_STATE={self.state}\nwhile [ $# -gt 0 ] && [ "$1" != bouchet ]; do shift; done\nshift\nexec bash -c "$*"\n')
        _exe(tmp / "fake_deploy.sh", f'#!/bin/bash\nd={self.S}/realready/code_fake\nmkdir -p $d/pipeline $d/scripts/bouchet\ncp {REPO}/scripts/bouchet/rs_*.s* $d/scripts/bouchet/\necho $d\n')
        self.session = tmp / "session"
        self.session.mkdir()
        self.ip, self.sp, self.rp = synthetic_session(self.session, g_err=1.0, f_err=5.0, plates=12)
        (self.session / "results.csv").rename(tmp / "results.csv")
        self.scans = self.session / "scans"
        for s in csv.DictReader(self.sp.open()):
            d = self.scans / s["scan_folder"]
            for sub in ("rgb", "depth", "conf"):
                (d / sub).mkdir(parents=True)
                (d / sub / "000000.jpg").write_bytes(b"x" * 64)
            (d / "frames.jsonl").write_text("{}\n")
            (d / "meta.json").write_text(json.dumps({"savedFrames": 300, "guideMode": s["mode"], "scanMode": "plated", "finishedAt": "2026-12-05T10:00:00Z"}))
        self.coord = tmp / "COORDINATION.md"
        self.coord.write_text("# log\n\n## 2026-12-05 08:00 CST MAIN - plain entry\n- nothing\n")
        self.prereg = tmp / "prereg.md"
        self.prereg.write_text("## 8. Amendments\n\n### A2, 2026-12-04: x\n\ntext\n\n## 9. Reproduce\n")
        self.remote = self.S / "realready" / "sessions" / "session"

    def markers(self):
        self.coord.write_text(self.coord.read_text() + f"\n## 2026-12-05 09:00 CST PLAN {D2} NO\n- reason\n\n## 2026-12-05 12:00 CST OWNER {D1}\n- starting\n")

    def a3(self, pipe="FROZEN1", order="automatic", frame=None):
        extra = "" if frame is None else f"**Frame handling:** N = {frame} frames per scan, evenly in time\n\n"
        self.prereg.write_text(self.prereg.read_text().replace("## 9. Reproduce", f"### A3, 2026-12-05: x\n\n**Primary pipeline:** {pipe}\n\n**Primary order:** {order}\n\n{extra}## 9. Reproduce"))

    def run(self, *args, check=None, **extra):
        env = dict(os.environ, RS_SSH=str(self.tmp / "fake_ssh"), RS_REMOTE_S=str(self.S), RS_DEPLOY=str(self.tmp / "fake_deploy.sh"), FAKE_STATE=str(self.state),
                   PATH=f"{self.bin}:{os.environ['PATH']}", **extra)
        p = subprocess.run(["bash", str(SCRIPT), str(self.session), "--coordination", str(self.coord), "--prereg", str(self.prereg), *args], capture_output=True, text=True, env=env, timeout=600)
        if check is not None:
            assert p.returncode == check, (p.returncode, p.stdout[-1500:], p.stderr[-800:])
        return p

    def sbatch(self) -> list[str]:
        f = self.state / "sbatch.log"
        return f.read_text().splitlines() if f.exists() else []

    def finish_chain(self):
        """What the last job of the chain leaves: DONE and the result files of every arm (a guided scan under FROZEN1 / CAP, a free scan under SEG / BASE) in both roots."""
        fetch = self.remote / "fetch"
        fetch.mkdir(parents=True, exist_ok=True)
        _frozen_all_arm(fetch / "root", self.tmp / "results.csv")
        _frozen_all_arm(fetch / "root_m", self.tmp / "results.csv")
        (fetch / "stage_status.json").write_text("{}")
        (fetch / "DONE").write_text("{}")


@pytest.fixture
def fake(tmp_path):
    return Fake(tmp_path)


def test_sheet_errors_stop_everything(fake):
    rows = list(csv.DictReader(fake.ip.open()))
    rows[0]["mass_before_g"] = "95 g"
    _write(fake.ip, R.ITEM_COLUMNS, rows)
    p = fake.run("--rehearsal", "--no-wait", check=2)
    assert "the sheets have errors" in p.stdout and fake.sbatch() == [] and not (fake.remote / "scans").exists()


def test_early_upload_needs_no_sheets_and_copies_each_finished_scan_once(fake):
    fake.ip.unlink()
    fake.sp.unlink()                                                                   # early upload needs no sheets at all
    unfinished = fake.scans / "20261205_090000_p99_g1"
    (unfinished / "rgb").mkdir(parents=True)
    (unfinished / "meta.json").write_text(json.dumps({"scanMode": "plated"}))          # no savedFrames: the scan is still being written
    p = fake.run("--stage", "early-upload", check=0)
    names = sorted(x.name for x in (fake.remote / "scans").iterdir())
    assert len(names) == 48 and unfinished.name not in names and (fake.remote / "scans" / names[0] / "meta.json").exists()
    assert not list((fake.remote / "scans").rglob("smooth_depth")) and p.stdout.count("uploaded ") == 48
    p2 = fake.run("--stage", "early-upload", check=0)
    assert "uploaded " not in p2.stdout and "early upload: 48 finished scan folder" in p2.stdout                  # nothing is copied twice
    marker = fake.session / "out" / "steps" / "upload" / f"{names[0]}.ok"
    assert marker.exists() and marker.read_text().split()[0].count(":") == 1
    # a folder that grows (a half-copied scan completed later) is synced again
    (fake.scans / names[0] / "rgb" / "000001.jpg").write_bytes(b"y" * 64)
    p3 = fake.run("--stage", "early-upload", check=0)
    assert p3.stdout.count("uploaded ") == 1 and (fake.remote / "scans" / names[0] / "rgb" / "000001.jpg").exists()


def test_a_real_session_is_refused_until_both_amendments_are_in_place(fake):
    p = fake.run("--no-wait", check=5)                                                  # no A2 headings: exit 5 before anything is submitted
    assert "WAITING FOR THE DECISION ENTRY" in p.stdout and "never writes" in p.stdout and fake.sbatch() == []
    fake.markers()
    p = fake.run("--no-wait", check=6)                                                  # A2 satisfied, A3 not registered: exit 6
    assert "A3 primary pipeline and stage order: no `### A3` section" in p.stdout and fake.sbatch() == []
    before = fake.coord.read_text()
    fake.a3()
    p = fake.run("--no-wait", check=0)
    assert "submit the chain" in p.stdout and len(fake.sbatch()) > 0
    assert fake.coord.read_text() == before                                             # the log was only read
    # --stage score refuses too when the amendments are not in place (a different log)
    fake.coord.write_text("# log\n")
    p = fake.run("--stage", "score", check=5)
    assert "gate refused" in p.stdout


def test_a_rehearsal_reports_the_gates_and_runs(fake):
    p = fake.run("--rehearsal", "--no-wait", check=0)
    assert "REHEARSAL: the gates are reported, not enforced" in p.stdout and "WAITING FOR THE DECISION ENTRY" in p.stdout and len(fake.sbatch()) > 0


def test_the_chain_is_submitted_in_the_documented_order(fake):
    fake.run("--rehearsal", "--no-wait", "--gpu-shards", "4", check=0)
    log = fake.sbatch()
    names = [next(w.split("=")[1] for w in ln.split() if w.startswith("--job-name=")) for ln in log]
    plan = json.loads((fake.session / "out" / "plan" / "plan.json").read_text())
    kg = sum(1 for c in plan["caps"] if c[0] == "G")
    kf = sum(1 for c in plan["caps"] if c[0] == "F")
    assert kg >= 1 and kf >= 1 and kg + kf == 4
    assert names == ["rs_prep"] + ["rs_gpu_a"] * 4 + ["rs_mid"] + ["rs_gpu_b"] * 4 + ["rs_run", "rs_mprep", "rs_m", "rs_tv", "rs_kfb", "rs_collect"]
    ids = {i: ln.split()[0] for i, ln in enumerate(log)}
    assert all("--nice=2000" in ln and "--account=cpsc4900" in ln for ln in log)
    assert f"--dependency=afterany:{ids[0]}" in log[1] and f"--dependency=afterany:{ids[1]}:{ids[2]}:{ids[3]}:{ids[4]}" in log[5]          # every GPU job of a stage gates the next stage
    assert "--array=0-47" in log[0] and "--array=0-47" in log[5] and "--dependency=afterany:" + ids[len(log) - 2] in log[-1]
    assert all("--mem=32G" in log[names.index(n)] for n in ("rs_mid", "rs_run", "rs_m", "rs_tv")) and "--mem=" not in log[0]            # whole-scan arrays get the memory of the plan
    # the three-volume readout (A3 point 6) is a CPU array that follows the masks-first run, in parallel with the kcal fallback; the collector waits for both and a failed readout never blocks it (afterany)
    i_m, i_tv, i_kfb = names.index("rs_m"), names.index("rs_tv"), names.index("rs_kfb")
    assert "STAGE=tv" in log[i_tv] and "--array=0-47" in log[i_tv] and f"--dependency=afterany:{ids[i_m]}" in log[i_tv] and f"--dependency=afterany:{ids[i_m]}" in log[i_kfb]
    assert f"--dependency=afterany:{ids[i_kfb]}:{ids[i_tv]}" in log[-1]
    assert any("CAPS=G00" in ln for ln in log) and any("CAPS=F00" in ln for ln in log) and (fake.remote / "root" / "lists" / "G00.txt").exists() and (fake.remote / "root" / "lists" / "F00.txt").exists()
    assert (fake.remote / "LAST_JOB").read_text().strip() == ids[len(log) - 1] and (fake.session / "out" / "chain" / "last_job").read_text().strip() == ids[len(log) - 1]
    g = (fake.remote / "root" / "lists" / "G00.txt").read_text()
    f = (fake.remote / "root" / "lists" / "F00.txt").read_text()
    assert "_g" in g and "_f" not in g and "_f" in f and "_g" not in f                                        # a tag holds one mode: its arms follow the mode


def test_restart_skips_a_running_chain_and_resubmits_a_dead_one(fake):
    fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    n = len(fake.sbatch())
    (fake.state / "squeue").write_text("RUNNING\n")
    p = fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    assert "still queued or running" in p.stdout and len(fake.sbatch()) == n                                  # nothing submitted twice
    (fake.state / "squeue").write_text("")
    p = fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    assert "ended without a DONE marker: submitting again" in p.stdout and len(fake.sbatch()) == 2 * n
    fake.finish_chain()
    p = fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    assert "finished earlier" in p.stdout and len(fake.sbatch()) == 2 * n                                     # a finished chain is not run again


def test_the_sheets_cannot_change_after_the_pipeline_was_submitted(fake):
    fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    rows = list(csv.DictReader(fake.ip.open()))
    rows[0]["disp_1_g"] = str(float(rows[0]["disp_1_g"]) + 1)
    _write(fake.ip, R.ITEM_COLUMNS, rows)
    fake.finish_chain()
    p = fake.run("--rehearsal", check=9)
    assert "sheets were changed after the pipeline was submitted" in p.stdout and not (fake.session / "out" / "results" / "SUMMARY.md").exists()


def test_a_finished_chain_is_fetched_and_scored(fake):
    fake.markers()
    fake.a3("CAP", "masks-first")
    fake.run("--no-wait", "--gpu-shards", "2", check=0)
    fake.finish_chain()
    p = fake.run(check=0)
    out = fake.session / "out"
    assert "the chain has finished" in p.stdout and (out / "fetch" / "DONE").exists() and (out / "fetch" / "root" / "runs" / "CAP" / "real").is_dir()
    md = (out / "results" / "SUMMARY.md").read_text()
    assert "primary pipeline = CAP" in md and "primary order = masks-first" in md and "| shipped (CAP / BASE) | masks-first | **PRIMARY** |" in md
    for f in ("per_scan_log.md", "failed_scans.md", "per_item_all.csv", "plan.json", "validate.txt", "tables/shipped/masks-first/tables.md", "tables/frozen/automatic/tables.md"):
        assert (out / "results" / f).exists(), f
    log = list(csv.DictReader((out / "results" / "per_scan_log.csv").open()))
    assert len(log) == 48 and all(r["status_fz_auto"] == "ok" and r["status_sh_m"] == "ok" for r in log)
    # restartable: the same command again fetches, scores and ends the same way
    p2 = fake.run(check=0)
    assert "finished earlier" in p2.stdout or "the chain has finished" in p2.stdout
    # the tables of the publish option contain no scan images and no raw run files
    pub = fake.tmp / "pub"
    fake.run("--stage", "score", "--publish", str(pub), check=0)
    assert (pub / "SUMMARY.md").exists() and not list(pub.rglob("*.jpg")) and not list(pub.rglob("runs"))


def test_the_fallback_wait_ends_with_done_or_says_the_chain_ended_without_it(fake):
    """Without scripts/tools/cluster_wait.sh the script checks the DONE marker and the queue itself: a chain that left the queue without DONE is exit 8, one that wrote DONE goes on to fetch and score."""
    fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    quick = dict(RS_NO_CLUSTER_WAIT="1", RS_SETTLE_S="1", RS_POLL_S="1")
    p = fake.run("--rehearsal", "--gpu-shards", "2", check=8, **quick)                                            # squeue shows nothing, no DONE
    assert "ended without the DONE marker" in p.stdout and not (fake.session / "out" / "results" / "SUMMARY.md").exists()
    (fake.state / "squeue").write_text("RUNNING\n")
    import threading
    threading.Timer(2.0, fake.finish_chain).start()                                                              # the chain finishes while the script is polling
    p = fake.run("--rehearsal", "--gpu-shards", "2", check=0, **quick)
    assert "the chain has finished" in p.stdout and (fake.session / "out" / "results" / "SUMMARY.md").exists()


def test_a_done_marker_that_shows_up_late_is_waited_for(fake):
    """Rehearsal 2 (2026-12-04): the collector wrote fetch/DONE at 15:37:09 and the login node still did not see it at 15:37:27 (NFS attribute cache), so the script said 'ended without the DONE marker'
    although the chain was complete.  The marker is looked for again (RS_SETTLE_S apart) before the chain is called unfinished."""
    fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    quick = dict(RS_NO_CLUSTER_WAIT="1", RS_SETTLE_S="1", RS_POLL_S="1")
    import threading
    threading.Timer(4.0, fake.finish_chain).start()                                                              # the job has left the queue; the marker becomes visible 4 s later
    p = fake.run("--rehearsal", "--gpu-shards", "2", check=0, **quick)
    assert "ended without the DONE marker" not in p.stdout and "the chain has finished" in p.stdout and (fake.session / "out" / "results" / "SUMMARY.md").exists()


def _chain_jobs(fake, session_name, **env):
    """rs_chain.sh run directly against the fake sbatch: [(job name, whole sbatch line)] in submission order."""
    code = fake.S / "realready" / "code_fake"
    sess = fake.S / "realready" / "sessions" / session_name
    (code / "pipeline").mkdir(parents=True, exist_ok=True)
    (sess / "root" / "lists").mkdir(parents=True, exist_ok=True)
    (sess / "root" / "lists" / "G00.txt").write_text("real\tx\n")
    (fake.state / "sbatch.log").unlink(missing_ok=True)
    e = dict(os.environ, RS_REMOTE_S=str(fake.S), FAKE_STATE=str(fake.state), PATH=f"{fake.bin}:{os.environ['PATH']}", **env)
    p = subprocess.run(["bash", str(REPO / "scripts" / "bouchet" / "rs_chain.sh"), str(code), str(sess), "G00", "3"], capture_output=True, text=True, env=e, timeout=120)
    assert p.returncode == 0, (p.stdout[-800:], p.stderr[-800:])
    return [(next(w.split("=")[1] for w in ln.split() if w.startswith("--job-name=")), ln) for ln in fake.sbatch()]


def test_rs_chain_default_job_names_are_unchanged_and_nothing_is_pinned(fake):
    jobs = _chain_jobs(fake, "t_default")
    assert [n for n, _ in jobs] == ["rs_prep", "rs_gpu_a", "rs_mid", "rs_gpu_b", "rs_run", "rs_mprep", "rs_m", "rs_tv", "rs_kfb", "rs_collect"]
    assert not any("--partition" in ln for _, ln in jobs)


def test_rs_chain_job_prefix_and_the_gpu_pin_for_the_sam3_jobs_only(fake):
    """Track MAIN/realsub runs the session chain under the job prefix rsub_ with every SAM 3 job on ONE GPU type (SAM 3 output differs between GPU types): the pin is on the two SAM 3 stages
    (gpu_a, gpu_b), not on the kcal-fallback job, and no CPU job gets a GPU partition."""
    jobs = _chain_jobs(fake, "t_pinned", JOB_PREFIX="rsub_", GPU_PARTITION="gpu_h200")
    assert [n for n, _ in jobs] == ["rsub_prep", "rsub_gpu_a", "rsub_mid", "rsub_gpu_b", "rsub_run", "rsub_mprep", "rsub_m", "rsub_tv", "rsub_kfb", "rsub_collect"]
    pinned = {n for n, ln in jobs if "--partition=gpu_h200" in ln}
    assert pinned == {"rsub_gpu_a", "rsub_gpu_b"}
    assert all("--nice=2000" in ln and "--account=cpsc4900" in ln for _, ln in jobs)
    assert (fake.S / "realready" / "sessions" / "t_pinned" / "LAST_JOB").read_text().strip() == jobs[-1][1].split()[0]


# ------------------------------------------------------------------------------------------------------------ frame subsampling (track MAIN/realsub)

def _real_scans(fake, n=130):
    """Replace the fake session's tiny scan folders by scans with real frame lists (n frames, steady 15 per second), so that they can be derived."""
    for s in csv.DictReader(fake.sp.open()):
        shutil.rmtree(fake.scans / s["scan_folder"])
        make_scan(fake.scans, s["scan_folder"], n=n, guide=s["mode"], low_from=0.75 if s["mode"] == "guided" else None, smooth=False, voxels=False)


def test_early_upload_with_subsample_sends_only_derived_folders_and_never_touches_the_full_scans(fake, tmp_path):
    root = tmp_path / "phone_scans"
    a = make_scan(root, "20261205_091500_p01_g1", n=200)
    b = make_scan(root, "20261205_092500_p01_f1", n=150, guide="free", low_from=None)
    unfinished = make_scan(root, "20261205_093500_p01_g2", n=100)
    m = json.loads((unfinished / "meta.json").read_text())
    del m["savedFrames"]
    (unfinished / "meta.json").write_text(json.dumps(m))
    before = {x.name: tree_hash(x) for x in (a, b, unfinished)}
    derived = tmp_path / "derived_root"
    p = fake.run("--stage", "early-upload", "--scans-root", str(root), "--subsample", "40", "--derived-root", str(derived), check=0)
    assert "frame handling: N = 40 from the command line" in p.stdout and "frames per scan: 40" in p.stdout
    r = fake.remote / "scans"
    assert sorted(x.name for x in r.iterdir()) == [a.name, b.name]                                                 # the unfinished scan is not touched
    for folder, full in ((a.name, 200), (b.name, 150)):
        rows = [json.loads(ln) for ln in (r / folder / "frames.jsonl").read_text().splitlines()]
        meta = json.loads((r / folder / "meta.json").read_text())
        assert len(rows) == 40 and meta["savedFrames"] == 40 and meta["subsample"]["source_frames"] == full and (r / folder / "subsample.json").is_file()
        assert len(list((r / folder / "rgb").iterdir())) == len(list((r / folder / "depth").iterdir())) == len(list((r / folder / "conf").iterdir())) == 40
        assert not (r / folder / "smooth_depth").exists() and not (r / folder / "coverage_voxels.bin").exists()
    assert {x.name: tree_hash(x) for x in (a, b, unfinished)} == before                                            # the full scans are only read
    assert (derived / "n40" / a.name / "meta.json").is_file()
    n_uploads = p.stdout.count(" uploaded ")
    p2 = fake.run("--stage", "early-upload", "--scans-root", str(root), "--subsample", "40", "--derived-root", str(derived), check=0)
    assert n_uploads == 2 and " uploaded " not in p2.stdout                                                        # a second round sends nothing
    p3 = fake.run("--stage", "early-upload", "--scans-root", str(root), "--subsample", "30", "--derived-root", str(derived), check=0)       # another N: derived again, replaced remotely, no stale frame left
    assert p3.stdout.count(" uploaded ") == 2
    assert len(list((r / a.name / "rgb").iterdir())) == 30 and len((r / a.name / "frames.jsonl").read_text().splitlines()) == 30


def test_a_scan_that_cannot_be_derived_is_reported_and_the_others_go_up(fake, tmp_path):
    root = tmp_path / "phone_scans"
    good = make_scan(root, "20261205_091500_p01_g1", n=120)
    bad = make_scan(root, "20261205_092500_p01_g2", n=120, lose=0)
    p = fake.run("--stage", "early-upload", "--scans-root", str(root), "--subsample", "40", check=0)
    assert "FAILED 1" in p.stdout and "no depth file" in p.stdout and "not uploaded" in p.stdout and sorted(x.name for x in (fake.remote / "scans").iterdir()) == [good.name]


def test_early_upload_only_plates(fake, tmp_path):
    root = tmp_path / "phone_scans"
    for nm in ("20261205_091500_p01_g1", "20261205_092500_p02_g1", "20261205_093500_p01_f1"):
        make_scan(root, nm, n=120)
    fake.run("--stage", "early-upload", "--scans-root", str(root), "--subsample", "all", "--only-plates", "P01", check=0)
    assert sorted(x.name for x in (fake.remote / "scans").iterdir()) == ["20261205_091500_p01_g1", "20261205_093500_p01_f1"]


def test_session_with_subsample_validates_the_full_scans_and_plans_the_derived_ones(fake):
    """The pre-registered minimum of 96 saved frames is checked on the FULL scan (130 frames here); the derived folders hold 40, which the validator would call invalid, so the plan, the disk check and the
    upload must read the derived folders only AFTER the validation of the full ones."""
    _real_scans(fake, 130)
    full_before = tree_hash(fake.scans)
    p = fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", "--subsample", "40", check=0)
    plan = json.loads((fake.session / "out" / "plan" / "plan.json").read_text())
    assert "step 1b frame subsampling: N = 40" in p.stdout and plan["n_scans"] == 48 and plan["skipped"] == []
    assert plan["total_frames"] == 48 * 40 and plan["scans_root"] == str(fake.session / "derived" / "n40")
    assert all(u["frames"] == 40 for u in plan["units"])
    assert "(about " in p.stdout and "h at the measured 0.75 MB/s" in p.stdout
    first = sorted(plan["units"], key=lambda u: u["folder"])[0]["folder"]
    assert len((fake.remote / "scans" / first / "frames.jsonl").read_text().splitlines()) == 40
    assert tree_hash(fake.scans) == full_before                                                                      # the full scans untouched by the whole run
    assert len(fake.sbatch()) > 0 and "STOP" not in p.stdout


def test_the_frame_handling_follows_the_registered_clause_and_refuses_a_conflict(fake):
    _real_scans(fake, 130)
    fake.markers()
    fake.a3("FROZEN1", "automatic", frame=48)
    p = fake.run("--no-wait", "--gpu-shards", "2", check=0)                                                         # auto: the registered N
    assert "frame handling: N = 48 from the registered amendment A3" in p.stdout
    assert json.loads((fake.session / "out" / "plan" / "plan.json").read_text())["total_frames"] == 48 * 48
    p = fake.run("--no-wait", "--subsample", "96", check=6)
    assert "conflicts with the registered amendment A3" in p.stdout and "Frame handling: N = 48" in p.stdout
    p = fake.run("--no-wait", "--subsample", "all", check=6)
    assert "conflicts with the registered amendment A3" in p.stdout
    p = fake.run("--no-wait", "--subsample", "96", "--rehearsal", check=0)                                          # a rehearsal may try other values
    assert "frame handling: N = 96 from the command line" in p.stdout


def test_without_a_registered_clause_the_default_is_all_frames(fake):
    p = fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    assert "frame handling: all frames" in p.stdout and not (fake.session / "derived").exists()
    plan = json.loads((fake.session / "out" / "plan" / "plan.json").read_text())
    assert plan["scans_root"] == str(fake.scans)


def test_the_all_frame_check_of_one_plate_runs_that_plate_under_its_own_id_and_is_not_scored(fake):
    _real_scans(fake, 130)
    fake.markers()
    fake.a3("FROZEN1", "automatic", frame=48)
    p = fake.run("--allframe-check", "P01", "--no-wait", "--gpu-shards", "2", check=0)
    out = fake.session / "out_allframe_p01"
    plan = json.loads((out / "plan" / "plan.json").read_text())
    assert "the all-frame check of the first plate" in p.stdout and plan["n_scans"] == 4 and {u["plate"] for u in plan["units"]} == {"P01"}
    assert plan["total_frames"] == 4 * 130 and plan["scans_root"] == str(fake.scans) and plan["remote_session"].endswith("session_allframe_p01")
    r = fake.S / "realready" / "sessions" / "session_allframe_p01" / "scans"
    assert len(list(r.iterdir())) == 4 and len((next(r.iterdir()) / "frames.jsonl").read_text().splitlines()) == 130          # all frames, not derived
    assert not (fake.session / "derived").exists()
    fake.finish_chain()
    p = fake.run("--allframe-check", "P01", "--stage", "all", "--no-wait", check=0)
    assert not (out / "results" / "SUMMARY.md").exists()


def test_the_allframe_check_uploads_the_full_scans_of_its_plate_during_the_day_and_waits_for_the_gates_to_submit(fake, tmp_path):
    """During the day: --allframe-check P01 --stage early-upload sends the FULL scans of plate P01 (no derived folder, no sheet needed) under the check's own remote id.  The chain of the check runs
    part-1 scans through the pipeline, so --stage submit is refused (exit 5) until the A2 entries exist, like the main run."""
    root = tmp_path / "phone_scans"
    a = make_scan(root, "20261205_091500_p01_g1", n=130)
    make_scan(root, "20261205_092500_p02_g1", n=130)
    p = fake.run("--stage", "early-upload", "--scans-root", str(root), "--allframe-check", "P01", check=0)
    r = fake.S / "realready" / "sessions" / "session_allframe_p01" / "scans"
    assert [x.name for x in r.iterdir()] == [a.name] and "frame handling: all frames from the command line (the all-frame check of the first plate)" in p.stdout
    assert len((r / a.name / "frames.jsonl").read_text().splitlines()) == 130 and not (r / a.name / "subsample.json").exists() and not (fake.session / "derived").exists()
    assert not (fake.S / "realready" / "sessions" / "session" / "scans").exists()                                # the main run's remote folder is untouched
    _real_scans(fake, 130)
    p = fake.run("--allframe-check", "P01", "--stage", "submit", check=5)
    assert "gate refused" in p.stdout and fake.sbatch() == []


def test_gpu_partition_option_pins_only_the_sam3_jobs(fake):
    """run_session.sh --gpu-partition P forwards GPU_PARTITION to rs_chain.sh: the SAM 3 stages (gpu_a, gpu_b) are pinned to one GPU type, nothing else is; without it nothing is pinned."""
    fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", check=0)
    assert not any("--partition=" in ln for ln in fake.sbatch())
    (fake.session / "out" / "chain" / "last_job").unlink()                                                     # a second submission under another id, pinned
    p = fake.run("--rehearsal", "--no-wait", "--gpu-shards", "2", "--gpu-partition", "gpu_h200", "--id", "pinned", check=0)
    pinned = [ln for ln in fake.sbatch() if "--partition=gpu_h200" in ln]
    names = {next(w.split("=")[1] for w in ln.split() if w.startswith("--job-name=")) for ln in pinned}
    assert names == {"rs_gpu_a", "rs_gpu_b"} and len(pinned) == 4 and "submit the chain" in p.stdout
