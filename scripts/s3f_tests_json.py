"""Summarise the pytest logs of a `tests` array of scripts/bouchet/s3f_fit.sbatch (docs/S3D_FIT.md A3.1) into one small JSON: per test file the counts of passed, failed and errored tests, the return code, and the python
version, code commit and job of the run.  Reads only the log lines the job wrote (its start line, its `cmd:` line, the pytest summary line, its end line).
    python3 scripts/s3f_tests_json.py LOGDIR JOBID OUT.json [PREFIX]        (LOGDIR holds <PREFIX>_tests-<JOBID>_<task>.out; PREFIX s3f = run 1, s3f2 = run 2 of stage 2d, default s3f)"""
import json
import re
import sys
from pathlib import Path


def summarise(logdir: Path, job: str, prefix: str = "s3f") -> dict:
    files, meta = {}, {}
    for p in sorted(Path(logdir).glob(f"{prefix}_tests-{job}_*.out"), key=lambda q: int(q.stem.rsplit("_", 1)[1])):
        t = p.read_text()
        m = re.search(rf"{prefix}_fit start kind tests task (\d+)/(\d+) host \S+ job (\S+) code (\S+) python (\S+)", t)
        cmd = re.search(r"^cmd: python -m pytest -q -p no:cacheprovider (\S+)", t, re.M)
        end = re.search(rf"{prefix}_fit end kind tests task \d+/\d+ job \S+ rc=(\d+) wall (\d+)s", t)
        summ = re.findall(r"^=*\s*((?:\d+ (?:passed|failed|errors?|skipped|deselected|warnings?)(?:, )?)+)\s+in [\d.]+s", t, re.M)
        counts = {k: 0 for k in ("passed", "failed", "error", "skipped")}
        for num, word in re.findall(r"(\d+) (passed|failed|errors?|skipped)", summ[-1] if summ else ""):
            counts["error" if word.startswith("error") else word] += int(num)
        if m:
            meta = {"job": job, "code": m.group(4), "python": m.group(5), "tasks": int(m.group(2))}
        files[Path(cmd.group(1)).name if cmd else p.name] = {**counts, "rc": int(end.group(1)) if end else None, "wall_s": int(end.group(2)) if end else None}
    return {**meta, "files": files, "n_files": len(files), "n_files_rc0": sum(1 for f in files.values() if f["rc"] == 0), "n_passed": sum(f["passed"] for f in files.values()),
            "n_failed": sum(f["failed"] for f in files.values()), "n_errors": sum(f["error"] for f in files.values())}


if __name__ == "__main__":
    out = summarise(Path(sys.argv[1]), sys.argv[2], sys.argv[4] if len(sys.argv) > 4 else "s3f")
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "files"}))
