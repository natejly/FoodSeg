"""Cluster runner protocol and the fake used by tests and local demos."""
from __future__ import annotations

import shlex
import shutil
from pathlib import Path
from typing import Protocol


class ClusterUnavailable(Exception):
    """The cluster cannot be reached (no ssh session, network down)."""


class Runner(Protocol):
    def submit(self, meal_id: str, scan_dir: Path) -> str: ...      # -> job id
    def poll(self, job_id: str) -> str: ...                          # queued|running|done|failed
    def fetch(self, meal_id: str, dest: Path) -> None: ...           # writes result.json + overlay.png into dest
    def alive(self) -> tuple[bool, str]: ...
    def log_tail(self, job_id: str) -> str: ...                      # last Slurm log lines ("" if unavailable)


class FakeRunner:
    """canned: dir with result.json + overlay.png to copy (fast). oracle_names: run foodscan.main locally in oracle mode instead."""

    def __init__(self, canned: Path | None = None, oracle_names: list[str] | None = None):
        self.canned, self.oracle_names = canned, oracle_names
        self.down = False
        self.drop_polls = 0       # next N polls raise ClusterUnavailable
        self.submitted: list[str] = []
        self._scans: dict[str, Path] = {}

    def _check(self):
        if self.down:
            raise ClusterUnavailable("fake cluster is down")

    def submit(self, meal_id, scan_dir):
        self._check()
        self.submitted.append(meal_id)
        self._scans[meal_id] = Path(scan_dir)
        return f"fake-{meal_id}"

    def poll(self, job_id):
        self._check()
        if self.drop_polls:
            self.drop_polls -= 1
            raise ClusterUnavailable("fake connection dropped")
        return "done"

    def fetch(self, meal_id, dest):
        self._check()
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        if self.oracle_names is not None:
            from foodscan.main import run
            run(self._scans[meal_id], dest, names=self.oracle_names)
        else:
            for f in ("result.json", "overlay.png"):
                shutil.copy(self.canned / f, dest / f)

    def log_tail(self, job_id):
        return ""

    def alive(self):
        return (False, "fake cluster is down: run `ssh bouchet` in a terminal") if self.down else (True, "fake cluster")


PROJ = "/nfs/roberts/project/cpsc4900/cpsc4900_njl36"
SCR = "/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36"
SSH_HINT = "Cannot reach the cluster. Run `ssh bouchet` in a terminal (complete Duo), then tap Retry."
_STATE = {"PENDING": "queued", "CONFIGURING": "queued", "RUNNING": "running", "COMPLETING": "running", "COMPLETED": "done"}


class BouchetRunner:
    """Runs foodscan.main on Bouchet via ssh/rsync (needs a live `ssh bouchet` ControlMaster session; BatchMode never prompts)."""
    SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "bouchet"]

    def __init__(self, timeout: int = 30, transfer_timeout: int = 600):
        self.timeout, self.transfer_timeout = timeout, transfer_timeout
        self.failure: dict[str, str] = {}      # job id -> Slurm log tail, for the server's error text

    def _run(self, cmd, timeout=None, ok=(0,), missing=None):
        import subprocess
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout or self.timeout)
        except (subprocess.TimeoutExpired, OSError) as e:
            raise ClusterUnavailable(f"{SSH_HINT} ({type(e).__name__})") from e
        if missing and p.returncode in (23, 24):
            raise RuntimeError(missing)
        if p.returncode not in ok:
            raise ClusterUnavailable(f"{SSH_HINT} ({cmd[0]} exit {p.returncode}: {(p.stderr or '').strip()[-200:]})")
        return p.stdout

    def _ssh(self, remote, **kw):
        return self._run(self.SSH + [remote], **kw)

    def alive(self):
        try:
            self._ssh("true")
            return True, "bouchet reachable"
        except ClusterUnavailable as e:
            return False, str(e)

    def log_tail(self, job_id):
        try:
            return self._ssh(f"tail -n 15 {shlex.quote(f'{PROJ}/logs/main-{job_id}.out')}")
        except ClusterUnavailable:
            return ""

    def submit(self, meal_id, scan_dir):
        if not Path(scan_dir).is_dir():
            raise FileNotFoundError(f"The scan files are gone from this laptop ({scan_dir}); rescan instead of retrying.")
        scan_dir = str(scan_dir).rstrip("/")
        self._ssh(f"mkdir -p {shlex.quote(f'{SCR}/demo_app/scans/{meal_id}')} {shlex.quote(f'{SCR}/demo_app/out/{meal_id}')}")
        self._run(["rsync", "-a", "-e", "ssh -o BatchMode=yes -o ConnectTimeout=8", scan_dir + "/",
                   f"bouchet:{shlex.quote(f'{SCR}/demo_app/scans/{meal_id}')}/"], timeout=self.transfer_timeout)
        out = self._ssh(f"sbatch --parsable {PROJ}/demo_app/scripts/bouchet/main.sbatch "
                        f"{shlex.quote(f'{SCR}/demo_app/scans/{meal_id}')} {shlex.quote(f'{SCR}/demo_app/out/{meal_id}')}")
        job = out.strip().split(";")[0]
        if not job.isdigit():
            raise ClusterUnavailable(f"sbatch gave no job id: {out.strip()[:200]!r}")
        return job

    def poll(self, job_id):
        out = self._ssh(f"sacct -j {shlex.quote(str(job_id))} -n -o State -X")
        words = out.split()
        if not words:
            return "queued"            # sacct has no row for a job submitted a moment ago
        st = _STATE.get(words[0].upper())
        if st:
            return st
        self.failure[job_id] = self.log_tail(job_id)
        return "failed"

    def fetch(self, meal_id, dest):
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        self._run(["rsync", "-a", "-e", "ssh -o BatchMode=yes -o ConnectTimeout=8", f"bouchet:{shlex.quote(f'{SCR}/demo_app/out/{meal_id}')}/result.json",
                   f"bouchet:{shlex.quote(f'{SCR}/demo_app/out/{meal_id}')}/overlay.png", str(dest) + "/"], timeout=self.transfer_timeout,
                  missing=f"The cluster job finished but result.json/overlay.png are missing for meal {meal_id}.")
