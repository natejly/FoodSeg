#!/usr/bin/env python3
"""s3f_syn_copy.py - bring the finished parts of block A of the synthetic sweep from the cluster to this machine (track MAIN/s3dfit, stage 1e; docs/S3D_FIT_METHODS.md 3.8 items 4 to 6).

ONE detached background script (stdlib only):  setsid nohup python3 scripts/bouchet/s3f_syn_copy.py > LOG 2>&1 &     (run from the repo root)

Every minute (every 5 minutes once block A is complete) it asks the cluster ONE question over ssh (the DONE / FAILED markers that the tasks of array A write in their folders, and the state of every task from sacct) and then:
  1. fetches every finished part of array A ONCE into results/s3dfit/synth/parts_cluster/<family>_<seed>.csv (through a temporary name; size and sha256 are checked against the marker the task wrote);
  2. block A, per scene: if results/s3dfit/synth/parts/<family>_<seed>.csv does not exist, the cluster's part is put there atomically (temporary name in the same folder, then a hard link that never replaces:
     the equivalent of `mv -n`), else parts/ is left untouched.  The decision uses file existence only; a part's content is never read (a task whose scene was lost to an exception writes no DONE marker: it is a failed
     task; the checks are on the line count, the byte count and a checksum, which the TASK computes);
     a scene whose local part is still being computed by a first-wave worker (its lock file says `old pool worker` and such a worker is alive; or a claim worker's lock with a live PID) is deferred for at most
     --defer-minutes after the cluster part is ready, so that the worker's own write cannot replace the cluster's part under it; after that the cluster part is put there read-only (the worker's late write then fails);
     the two scenes of the same-machine determinism check (sphere_5, sphere_8) are held for --det-hold-minutes while their fresh local recompute runs and compare_<scene>.json does not exist yet, so that
     stage1c/det_watch.sh compares the first wave's own part with the recompute and never a cluster part;
  3. every scene's source goes to results/s3dfit/synth/parts_provenance.tsv (scene, block, source local|cluster, time CST, the time the cluster's task ended, note): local parts get their line when they are first seen
     (the time of the file), cluster parts when they are put in parts/;
  4. a task of array A or B that FAILED / TIMEOUT / OUT_OF_MEMORY / NODE_FAIL is reported and resubmitted ONCE (memory doubled after OUT_OF_MEMORY, 20 h after TIMEOUT); a second failure is reported and left alone;
     array B is watched by sacct only: its folders and parts are never listed, copied or opened;
  5. when all scenes of block A have a part in parts/: the sentinel (a `sleep` that keeps the freeze worker's wait script from ending) is killed, BLOCK_A_COMPLETE.txt is written, and the script goes on (every 5 minutes)
     until no task of A or B is pending or running (so that every cluster part of block A is fetched for the comparison and failed tasks are resubmitted once); then the final comparison and COPY_EXIT.txt.
The environment comparison (pipeline/tools/s3dfit_env_compare.py, differences only, no value) of every block-A scene that has a LOCAL part in parts/ and a part in parts_cluster/ is written to
results/s3dfit/synth/determinism/env_compare.json whenever a new pair becomes available.
Any end of this script (complete, signal, too many errors) kills the sentinel and writes the exit file COPY_EXIT.txt, so that the wait script never waits for a copy script that is gone.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

FAIL_STATES = {"FAILED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL", "BOOT_FAIL", "DEADLINE"}
ACTIVE_STATES = {"PENDING", "RUNNING", "COMPLETING", "REQUEUED", "RESIZING", "SUSPENDED", "CONFIGURING", "UNKNOWN"}
DET_SCENES = ("sphere_5", "sphere_8")        # the two block-A scenes of the same-machine determinism check (stage1c/det_watch.sh compares parts/<scene>.csv with a fresh local recompute)
PROV_HEAD = "scene\tblock\tsource\ttime_cst\tcluster_task_end\tnote\n"
JOBS_HEAD = "block\tjob_id\tarray\tsubmitted_cst\tcode_dir\tmem\ttime\tnice\tnote\n"


def now() -> str:
    return time.strftime("%F %T")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def read_tasks(path: Path) -> list[str]:
    out = []
    for ln in path.read_text().splitlines():
        if ln.strip():
            f, s = ln.split("\t")[:2]
            out.append(f"{f}_{s}")
    return out


def index_set(spec: str) -> set[int]:
    """'0-69' / '5' / '3,7,10-12' (an optional %N throttle is ignored) -> set of indexes."""
    out: set[int] = set()
    for part in spec.split("%")[0].split(","):
        if "-" in part:
            a, b = part.split("-")
            out |= set(range(int(a), int(b) + 1))
        elif part.strip():
            out.add(int(part))
    return out


class Copier:
    def __init__(self, a):
        self.a = a
        self.root = Path(a.root).resolve()
        self.res = Path(a.results) if a.results else self.root / "results" / "s3dfit" / "synth"
        self.parts, self.pc, self.locks = self.res / "parts", self.res / "parts_cluster", self.res / "locks"
        self.work = Path(a.workdir)
        self.prov = self.res / "parts_provenance.tsv"
        self.jobs_file = Path(a.jobs_file) if a.jobs_file else self.res / "cluster_jobs.tsv"
        self.tasks = {b: Path(getattr(a, f"tasks_{b}") or self.res / f"cluster_tasks_{b}.tsv") for b in "AB"}
        self.scenes = {b: read_tasks(self.tasks[b]) for b in "AB"}
        self.recorded: set[str] = set()
        self.defer_since: dict[str, float] = {}
        self.deferred_logged: set[str] = set()
        self.given_up: set[tuple[str, int]] = set()
        self.fetch_fail: dict[str, int] = {}
        self.n_pairs = -1
        self.complete_at: str | None = None
        for d in (self.parts, self.pc, self.work, self.res / "determinism"):
            d.mkdir(parents=True, exist_ok=True)
        if self.prov.exists():
            self.recorded = {ln.split("\t")[0] for ln in self.prov.read_text().splitlines()[1:] if ln.strip()}
        else:
            self.prov.write_text(PROV_HEAD)
        self.logf = open(self.work / "copy.log", "a", buffering=1)
        self.stop = False

    # ---------------------------------------------------------------------------------------------------------------------------------- log, files
    def log(self, msg: str) -> None:
        line = f"{now()} {msg}"
        print(line, flush=True)
        self.logf.write(line + "\n")

    def record(self, scene: str, block: str, source: str, t: str, ended: str = "", note: str = "") -> None:
        if scene in self.recorded:
            return
        with open(self.prov, "a") as f:
            f.write(f"{scene}\t{block}\t{source}\t{t}\t{ended}\t{note}\n")
        self.recorded.add(scene)

    def read_jobs(self) -> list[dict]:
        rows = []
        if not self.jobs_file.exists():
            return rows
        lines = self.jobs_file.read_text().splitlines()
        head = lines[0].split("\t")
        for ln in lines[1:]:
            if ln.strip():
                r = dict(zip(head, ln.split("\t")))
                r["idx"] = index_set(r["array"])
                r["active"] = "superseded" not in r.get("note", "")
                rows.append(r)
        return rows

    def append_job(self, block: str, job_id: str, idx: int, code_dir: str, mem: str, tl: str, nice: str, note: str) -> None:
        with open(self.jobs_file, "a") as f:
            f.write(f"{block}\t{job_id}\t{idx}\t{now()}\t{code_dir}\t{mem}\t{tl}\t{nice}\t{note}\n")

    # ------------------------------------------------------------------------------------------------------------------------------------ remote
    def remote(self, cmd: str, timeout: int = 120, stdout=None):
        a = self.a
        if a.transport == "ssh":
            argv = ["ssh", "-o", "BatchMode=yes", "-o", "ControlMaster=no", "-o", f"ControlPath={os.path.expanduser('~')}/.ssh/cm/%r@%h:%p", "bouchet", cmd]
            env = None
        else:
            argv = ["bash", "-c", cmd]
            env = dict(os.environ, PATH=f"{a.stub_bin}:{os.environ['PATH']}")
        return subprocess.run(argv, stdout=stdout if stdout is not None else subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, env=env)

    def query(self, job_ids: list[str]):
        """(done markers by scene, failed markers by scene, sacct states by (job id, idx), pending count by (job id)) or None when the cluster did not answer."""
        R = self.a.remote_root
        cmd = (f'R={R}; for d in $R/A/*/; do [ -d "$d" ] || continue; n=$(basename "$d"); if [ -f "$d/DONE" ]; then echo "DONE $n $(cat "$d/DONE")"; '
               f'elif [ -f "$d/FAILED" ]; then echo "FAILED $n $(cat "$d/FAILED")"; fi; done; echo "#SACCT"; '
               f'sacct -n -P -X -j {",".join(job_ids)} --format=JobID,State,Elapsed,End 2>&1; echo "#END"')
        try:
            r = self.remote(cmd)
        except subprocess.TimeoutExpired:
            return None
        out = r.stdout.decode(errors="replace")
        if r.returncode != 0 or "#END" not in out:
            return None
        done, failed, states, pending = {}, {}, {}, {}
        mode = "markers"
        for ln in out.splitlines():
            if ln == "#SACCT":
                mode = "sacct"
                continue
            if ln == "#END":
                break
            if mode == "markers":
                f = ln.split(" ", 2)
                if len(f) >= 3 and f[0] in ("DONE", "FAILED"):
                    kv = dict(x.split("=", 1) for x in f[2].split() if "=" in x)
                    (done if f[0] == "DONE" else failed)[f[1]] = kv
            else:
                f = ln.split("|")
                if len(f) < 3:
                    continue
                m1, m2 = re.match(r"^(\d+)_(\d+)$", f[0]), re.match(r"^(\d+)_\[([\d,\-]+)(?:%\d+)?\]$", f[0])
                st = f[1].split()[0] if f[1] else "UNKNOWN"
                if m1:
                    states[(m1.group(1), int(m1.group(2)))] = st
                elif m2:
                    for i in index_set(m2.group(2)):
                        states[(m2.group(1), i)] = st
        return done, failed, states

    def fetch(self, scene: str, marker: dict) -> bool:
        """Fetch parts/<scene>.csv of array A through a temporary name; check size and sha256 against the task's marker; rename."""
        dest = self.pc / f"{scene}.csv"
        tmp = self.pc / f".{scene}.csv.tmp{os.getpid()}"
        src = f"{self.a.remote_root}/A/{scene}/parts/{scene}.csv"
        try:
            with open(tmp, "wb") as f:
                r = self.remote(f"cat {shlex.quote(src)}", timeout=600, stdout=f)
            ok = r.returncode == 0 and tmp.stat().st_size == int(marker.get("bytes", -1)) and sha256_file(tmp) == marker.get("sha256")
        except Exception as e:                                                                              # noqa: BLE001
            self.log(f"fetch of {scene} failed: {e!r}")
            ok = False
        if not ok:
            tmp.unlink(missing_ok=True)
            self.fetch_fail[scene] = self.fetch_fail.get(scene, 0) + 1
            self.log(f"fetch of {scene}: transfer or checksum not ok (try {self.fetch_fail[scene]})")
            return False
        os.replace(tmp, dest)
        self.log(f"fetched {scene}: {dest.stat().st_size} bytes, sha256 {marker['sha256'][:12]}, task wall {marker.get('wall_s', '?')} s, ended {marker.get('end', '?')}")
        return True

    # --------------------------------------------------------------------------------------------------------------------------- local workers
    @staticmethod
    def _alive_python(pid: int) -> bool:
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
        except OSError:
            return False
        return "s3dfit_synth" in cmd or "multiprocessing" in cmd or cmd.startswith("sleep")

    def any_old_worker_alive(self) -> bool:
        f = Path(self.a.old_pids_file)
        if not f.exists():
            return False
        return any(self._alive_python(int(p)) for p in f.read_text().split() if p.isdigit())

    @staticmethod
    def _recompute_alive(scene: str) -> bool:
        """A fresh local recompute of the scene for the determinism check is running (a process whose command line names its output folder)."""
        key = f"determinism/recompute_{scene}".encode()
        for d in Path("/proc").iterdir():
            if d.name.isdigit():
                try:
                    if key in (d / "cmdline").read_bytes():
                        return True
                except OSError:
                    continue
        return False

    def det_pending(self, scene: str) -> bool:
        """The determinism check of this scene is not done yet (no compare_<scene>.json) and its recompute still runs: the part in parts/ must stay the first wave's own."""
        return scene in DET_SCENES and not (self.res / "determinism" / f"compare_{scene}.json").exists() and self._recompute_alive(scene)

    def hold_minutes(self, scene: str) -> float:
        return max(self.a.defer_minutes, self.a.det_hold_minutes) if scene in DET_SCENES else self.a.defer_minutes

    def local_pending(self, scene: str) -> bool:
        """A local worker may still write parts/<scene>.csv: its lock file exists and its owner is alive (lock metadata only); or the determinism check of the scene is still waiting for the first wave's part."""
        if self.det_pending(scene):
            return True
        lock = self.locks / f"{scene}.lock"
        if not lock.exists():
            return False
        txt = lock.read_text()[:120]
        if txt.startswith("old pool worker"):
            return self.any_old_worker_alive()
        first = txt.split()[0] if txt.split() else ""
        return first.isdigit() and self._alive_python(int(first))

    def kill_sentinel(self) -> None:
        f = Path(self.a.sentinel_pid_file)
        if not f.exists():
            return
        pid = int(f.read_text().split()[0])
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode().strip()
        except OSError:
            self.log(f"sentinel {pid} is gone already")
            return
        if cmd.startswith("sleep "):
            os.kill(pid, signal.SIGTERM)
            self.log(f"sentinel {pid} ({cmd}) killed")
        else:
            self.log(f"pid {pid} is not the sentinel (cmdline {cmd[:40]!r}): not killed")

    # ------------------------------------------------------------------------------------------------------------------------------ one round
    def state_of(self, jobs: list[dict], states: dict, block: str, idx: int):
        for r in reversed(jobs):
            if r["active"] and r["block"] == block and idx in r["idx"]:
                return r, states.get((r["job_id"], idx), "UNKNOWN")
        return None, "UNKNOWN"

    def resubmit(self, jobs: list[dict], block: str, idx: int, state: str) -> None:
        prior = sum(1 for r in jobs if r["block"] == block and r.get("note", "").startswith("resubmission") and idx in r["idx"])
        scene = self.scenes[block][idx]
        if prior >= 1:
            if (block, idx) not in self.given_up:
                self.given_up.add((block, idx))
                self.log(f"FAILED TWICE: block {block} task {idx} = {scene} (state {state}); not resubmitted again")
            return
        row, _ = self.state_of(jobs, {}, block, idx)
        mem, tl, nice, code = row["mem"], row["time"], row["nice"], row["code_dir"]
        if state == "OUT_OF_MEMORY":
            gb = int(re.match(r"(\d+)", mem).group(1))
            mem = f"{gb * 2}G"
        if state == "TIMEOUT":
            tl = "20:00:00"
        cmd = shlex.split(self.a.submit_cmd.format(code=code, block=block, idx=idx, mem=mem, time=tl, nice=nice))
        r = None
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=180, cwd=self.root)
            jid = r.stdout.decode().strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else ""
        except Exception as e:                                                                              # noqa: BLE001
            jid = ""
            self.log(f"resubmission of block {block} task {idx} raised {e!r}")
        if not jid.isdigit():
            self.log(f"resubmission of block {block} task {idx} = {scene} failed (rc {getattr(r, 'returncode', '?')}); will retry in the next round")
            return
        self.append_job(block, jid, idx, code, mem, tl, nice, f"resubmission of task {idx} = {scene} after {state}")
        self.log(f"FAILED ({state}): block {block} task {idx} = {scene}: resubmitted once as job {jid} (mem {mem}, time {tl})")

    def round(self) -> dict | None:
        jobs = self.read_jobs()
        ids = sorted({r["job_id"] for r in jobs if r["active"]})
        q = self.query(ids)
        if q is None:
            self.log("the cluster did not answer (or the query failed); next round")
            return None
        done, failed, states = q
        A = self.scenes["A"]
        # 1. fetch the finished parts of array A once
        nfetch = 0
        for sc in A:
            if sc in done and done[sc].get("rc") == "0" and not (self.pc / f"{sc}.csv").exists() and self.fetch_fail.get(sc, 0) < 5:
                if nfetch >= 25:
                    break
                nfetch += 1
                self.fetch(sc, done[sc])
        # 2. resubmit the failed tasks (once)
        for block in "AB":
            for idx, sc in enumerate(self.scenes[block]):
                row, st = self.state_of(jobs, states, block, idx)
                if st in FAIL_STATES and not (block == "A" and sc in done):
                    self.resubmit(jobs, block, idx, st)
        # 3. the rule of note 3.8 item 4, per scene of block A; the local lines of the provenance file
        for sc in A:
            dest, cp = self.parts / f"{sc}.csv", self.pc / f"{sc}.csv"
            if dest.exists():
                if sc not in self.recorded and time.time() - dest.stat().st_mtime > 10:
                    if cp.exists() and sha256_file(cp) == sha256_file(dest):
                        self.record(sc, "A", "cluster", time.strftime("%F %T", time.localtime(dest.stat().st_mtime)), done.get(sc, {}).get("end", ""), "placed by an earlier run of this script (line missing)")
                    else:
                        self.record(sc, "A", "local", time.strftime("%F %T", time.localtime(dest.stat().st_mtime)), done.get(sc, {}).get("end", ""), "local part first (time of the file)")
                continue
            if not cp.exists():
                continue
            readonly = False
            if self.local_pending(sc):
                t0 = self.defer_since.setdefault(sc, time.time())
                if time.time() - t0 < self.hold_minutes(sc) * 60:
                    if sc not in self.deferred_logged:
                        self.deferred_logged.add(sc)
                        self.log(f"{sc}: the cluster part is ready, a local worker (or the determinism check) may still need parts/{sc}.csv for its own: deferred for at most {self.hold_minutes(sc):g} min")
                    continue
                readonly = True
            tmp = self.parts / f".{sc}.csv.cl{os.getpid()}"
            shutil.copyfile(cp, tmp)
            if sha256_file(tmp) != sha256_file(cp):
                tmp.unlink(missing_ok=True)
                self.log(f"{sc}: the copy into parts/ does not match; next round")
                continue
            try:
                os.link(tmp, dest)
                placed = True
            except FileExistsError:
                placed = False
            tmp.unlink(missing_ok=True)
            if placed:
                if readonly:
                    os.chmod(dest, 0o444)
                self.record(sc, "A", "cluster", now(), done.get(sc, {}).get("end", ""), "cluster part first" + ("; put read-only: a local worker was still running" if readonly else ""))
                self.log(f"{sc}: cluster part put in parts/ (no local part existed)" + (" READ-ONLY (deferral over, a local worker is still running)" if readonly else ""))
            else:
                self.log(f"{sc}: a local part appeared at the same moment; parts/ untouched")
        for sc in self.scenes["B"]:                                                                          # block B: only the local parts that exist (names and times), nothing of the cluster's
            dest = self.parts / f"{sc}.csv"
            if dest.exists() and sc not in self.recorded and time.time() - dest.stat().st_mtime > 10:
                self.record(sc, "B", "local", time.strftime("%F %T", time.localtime(dest.stat().st_mtime)), "", "local part of the first wave (block B, kept unopened)")
        # 4. summary
        n_parts = sum(1 for sc in A if (self.parts / f"{sc}.csv").exists())
        n_cl = sum(1 for sc in A if (self.pc / f"{sc}.csv").exists())
        src = {}
        if self.prov.exists():
            for ln in self.prov.read_text().splitlines()[1:]:
                f = ln.split("\t")
                if len(f) >= 3 and f[1] == "A":
                    src[f[2]] = src.get(f[2], 0) + 1
        cnt = {b: {} for b in "AB"}
        for b in "AB":
            for idx, sc in enumerate(self.scenes[b]):
                _, st = self.state_of(jobs, states, b, idx)
                if b == "A" and sc in done:
                    st = "DONE"
                cnt[b][st] = cnt[b].get(st, 0) + 1
        self.log(f"block A in parts/: {n_parts} of {len(A)} (provenance {src}); parts_cluster/: {n_cl}; array A {dict(sorted(cnt['A'].items()))}; array B {dict(sorted(cnt['B'].items()))}")
        missing = [sc for sc in A if not (self.parts / f"{sc}.csv").exists()]
        can_come = []
        for sc in missing:
            idx = A.index(sc)
            _, st = self.state_of(jobs, states, "A", idx)
            prior = sum(1 for r in jobs if r["block"] == "A" and r.get("note", "").startswith("resubmission") and idx in r["idx"])
            if (st in ACTIVE_STATES) or (sc in done and self.fetch_fail.get(sc, 0) < 5) or (st in FAIL_STATES and prior == 0) or (self.pc / f"{sc}.csv").exists() or self.local_pending(sc):
                can_come.append(sc)
        return {"n_parts": n_parts, "n_cl": n_cl, "cnt": cnt, "done": done, "missing": missing, "stuck": bool(missing) and not can_come}

    # ---------------------------------------------------------------------------------------------------------------------------- comparison
    def ec(self):
        if getattr(self, "_ec", None) is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location("s3dfit_env_compare", self.root / "pipeline" / "tools" / "s3dfit_env_compare.py")
            mod = importlib.util.module_from_spec(spec)
            sys.modules["s3dfit_env_compare"] = mod
            spec.loader.exec_module(mod)
            self._ec = mod
        return self._ec

    def compare(self) -> None:
        EC = self.ec()
        pairs = 0
        src = EC.read_provenance_sources(self.prov)
        for sc in self.scenes["A"]:
            if (self.parts / f"{sc}.csv").exists() and (self.pc / f"{sc}.csv").exists() and src.get(sc) == "local":
                pairs += 1
        if pairs == self.n_pairs:
            return
        self.n_pairs = pairs
        out = self.res / "determinism" / "env_compare.json"
        EC.main(["--local-dir", str(self.parts), "--cluster-dir", str(self.pc), "--tasks", str(self.tasks["A"]), "--provenance", str(self.prov), "--json", str(out)])
        self.log(f"environment comparison written ({pairs} block-A scenes with a local part and a cluster part): {out}")

    # ------------------------------------------------------------------------------------------------------------------------------ main loop
    def exit_file(self, reason: str, last: dict | None) -> None:
        a_ok = sum(1 for sc in self.scenes["A"] if (self.parts / f"{sc}.csv").exists())
        txt = [f"{now()} copy script ended: {reason}", f"block A in parts/: {a_ok} of {len(self.scenes['A'])}", f"block A complete first seen: {self.complete_at}"]
        if last:
            txt.append(f"array A states: {dict(sorted(last['cnt']['A'].items()))}; array B states: {dict(sorted(last['cnt']['B'].items()))}")
        (self.work / "COPY_EXIT.txt").write_text("\n".join(txt) + "\n")
        self.log(f"exit file written: {reason}")

    def run(self) -> int:
        a = self.a
        (self.work / "copy.pid").write_text(f"{os.getpid()}\n")
        self.log(f"copy script started, pid {os.getpid()}, transport {a.transport}, results {self.res}")

        def on_signal(signum, _frm):
            self.stop = True

        signal.signal(signal.SIGTERM, on_signal)
        signal.signal(signal.SIGINT, on_signal)
        t_start, errors, last, stuck = time.time(), 0, None, 0
        reason = "unknown"
        while True:
            try:
                last = self.round() or last
                errors = 0
                if last is not None:
                    self.compare()
                    complete = last["n_parts"] >= len(self.scenes["A"])
                    stuck = stuck + 1 if last["stuck"] else 0
                    if stuck >= 3:
                        reason = f"block A cannot be completed: {len(last['missing'])} scenes have no part and no task or worker that can still deliver one: {last['missing'][:8]}"
                        break
                    if complete and self.complete_at is None:
                        self.complete_at = now()
                        (self.work / "BLOCK_A_COMPLETE.txt").write_text(f"{self.complete_at} all {len(self.scenes['A'])} scenes of block A have a part in parts/\n")
                        self.log("BLOCK A COMPLETE in parts/")
                        self.kill_sentinel()
                    if complete:
                        active = sum(n for b in "AB" for st, n in last["cnt"][b].items() if st in ACTIVE_STATES)
                        if active == 0:
                            reason = "block A complete and no task of A or B is pending or running"
                            break
            except Exception:                                                                              # noqa: BLE001
                errors += 1
                self.log("round raised:\n" + traceback.format_exc())
                if errors >= 30:
                    reason = "30 rounds in a row raised an exception"
                    break
            if self.stop:
                reason = "stopped by a signal"
                break
            if a.once:
                reason = "--once"
                break
            if time.time() - t_start > a.max_hours * 3600:
                reason = f"--max-hours {a.max_hours} reached"
                break
            for _ in range(int(a.interval2 if self.complete_at else a.interval)):
                if self.stop:
                    break
                time.sleep(1)
        if reason != "--once":
            try:
                self.compare()
            except Exception:                                                                              # noqa: BLE001
                self.log("final comparison raised:\n" + traceback.format_exc())
            self.kill_sentinel()
            self.exit_file(reason, last)
        return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--results", default="")
    ap.add_argument("--workdir", default="/home/nate/data/foodseg_main/s3dfit/stage1e")
    ap.add_argument("--remote-root", default="/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/synth_cl")
    ap.add_argument("--transport", choices=["ssh", "local"], default="ssh")
    ap.add_argument("--stub-bin", default="")
    ap.add_argument("--sentinel-pid-file", default="/home/nate/data/foodseg_main/s3dfit/stage1e/sentinel.pid")
    ap.add_argument("--old-pids-file", default="/home/nate/data/foodseg_main/s3dfit/stage1c/old_worker_pids.txt")
    ap.add_argument("--jobs-file", default="")
    ap.add_argument("--tasks-A", dest="tasks_A", default="")
    ap.add_argument("--tasks-B", dest="tasks_B", default="")
    ap.add_argument("--submit-cmd", default="bash scripts/bouchet/s3f_syn_submit.sh {code} {block} {idx} {mem} {time} {nice}")
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--interval2", type=int, default=300)
    ap.add_argument("--defer-minutes", type=float, default=30.0)
    ap.add_argument("--det-hold-minutes", type=float, default=120.0)
    ap.add_argument("--max-hours", type=float, default=36.0)
    ap.add_argument("--once", action="store_true")
    return Copier(ap.parse_args(argv)).run()


if __name__ == "__main__":
    sys.exit(main())
