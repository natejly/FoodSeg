"""Cluster runner protocol and the fake used by tests and local demos."""
from __future__ import annotations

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

    def alive(self):
        return (False, "fake cluster is down: run `ssh bouchet` in a terminal") if self.down else (True, "fake cluster")
