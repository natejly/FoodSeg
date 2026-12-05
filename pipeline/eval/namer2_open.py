"""namer2_open: the open-model arms of track MAIN/namer2 (docs/NAMER2.md 0.4: X2, N1, X1, N5) against the vLLM server of the job (cluster, scripts/bouchet/nm2_gpu.sbatch).
Standard library, eval.namer2_core, eval.cropname_arms and eval.name3d_run.Caller2 (openai is imported by Caller2 when a call is first needed): no foodscan, no numpy.

    python -m eval.namer2_open --data DIR --crops-root val=PATH,dev=PATH,sealed=PATH --out DIR --sets val,dev,sealed --arms X2,N1,X1,N5 --model q32 [--workers 48] [--limit N]
    python -m eval.namer2_open --check  --data DIR --crops-root ... [--sets ...] [--limit N]    pre-flight, no server: instance tables, crop files, lists (exit 2 on any problem)
    python -m eval.namer2_open --counts --out DIR [--sets ...] [--arms ...]                     one line with the status counts of the written files

DIR/<set>/instances.jsonl is the table of eval.namer2_data (set, scene, inst, crops, list10, list30, a5_name); an instance's images are <crops root of its set>/<crop> for its crops (at most five).
Arms run in the order X2, N1, X1, N5 whatever the order of --arms (N5 needs the free names of X2), each over every set:
    X2   free naming (three names)                     N1   chooser over list10 + "none of these"
    X1   chooser over list30 + "none of these"         N5   chooser over union_list(list10, X2's names of the same instance) + "none of these"
The prompt and the schema of an instance are exactly eval.namer2_core.instance_task (nothing else is sent but the image bytes); the call is eval.name3d_run.Caller2 (temperature 0, strict JSON
schema, no thinking), one log per arm = OUT/<arm>/calls.jsonl, which is the resume cache (keyed by image bytes + text + schema + model).

Output OUT/<arm>/<set>.jsonl, one record per instance in table order (eval.namer2_core.out_record), written atomically when the (arm, set) is finished:
    status ok     chooser: `choice` is the candidate; free: `names` are the cleaned names in answer order and `choice` is the first one (the name that is priced)
    status none   chooser answered "none of these"            status bad   unparseable answer, or a name outside the list      status error   server error (no answer)
    list = the candidate list shown (without the none entry; N5: the union), pt / ct = prompt / completion tokens of the call.
Resume: an (arm, set) is skipped when its file holds a record for every instance, none with status error, and (chooser arms) with the list this run would show (so an N5 file built on an older
X2 file is redone); otherwise it is redone and the calls already logged cost nothing.  A logged call that failed is NOT an answer: it is asked again on the next run.
N5 on an instance whose X2 call failed (status error) is not called: it gets status error too, and the next run, which redoes X2 first, completes both.
Exit status: 0 all instances answered (ok / none / bad), 3 some record has status error (files written; run the same command again), 2 usage or data problem (nothing was called).
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from collections import Counter
from pathlib import Path

from eval import namer2_core as K
from eval.name3d_run import Caller2

ORDER = ("X2", "N1", "X1", "N5")              # run order: N5 needs the free names of X2
REQUIRED = ("set", "scene", "inst", "crops", "list10", "list30")
EXIT_ERRORS = 3                               # the files are written but some instances have status error (as eval.frozen_gpu a5-vlm: the exit status of the job says so)


class Fatal(Exception):
    """A usage or data problem that makes the run pointless (wrong crops root, no X2 output for N5, ...): reported on stderr, exit status 2, before any call is made."""


# ---------------------------------------------------------------- inputs
def parse_crops_root(spec: str) -> dict[str, Path]:
    """'val=PATH,dev=PATH,sealed=PATH' -> {set: Path}."""
    out: dict[str, Path] = {}
    for part in (spec or "").split(","):
        if not part.strip():
            continue
        name, eq, path = part.partition("=")
        if not eq or not name.strip() or not path.strip():
            raise Fatal(f"bad --crops-root entry {part!r}: want <set>=<path>")
        out[name.strip()] = Path(path.strip())
    return out


def load_table(data: Path, sname: str, limit: int | None = None) -> list[dict]:
    """The instance table of a set (the first `limit` rows for a smoke test)."""
    p = Path(data) / sname / "instances.jsonl"
    if not p.is_file():
        raise Fatal(f"no instance table {p}")
    try:
        rows = K.read_jsonl(p)
    except ValueError as e:
        raise Fatal(f"{p}: {e}")
    for r in rows:
        miss = [k for k in REQUIRED if k not in r]
        if miss:
            raise Fatal(f"{p}: a row lacks {miss}")
        if r["set"] != sname:
            raise Fatal(f"{p}: a row of set {r['set']!r} in the table of set {sname!r}")
    dup = [k for k, n in Counter(K.ikey(r) for r in rows).items() if n > 1]
    if dup:
        raise Fatal(f"{p}: {len(dup)} instance key(s) twice, first {dup[0]}")
    return rows[:limit] if limit else rows


def crop_paths(r: dict, root: Path) -> list[Path]:
    """The images of an instance: its crops (at most five) under the crops root of its set."""
    return [Path(root) / c for c in r["crops"][:K.MAX_CROPS]]


def table_problems(tables: dict[str, list[dict]], roots: dict[str, Path]) -> list[str]:
    """Everything that would make a call fail or be meaningless, found without a server: missing crops root / crop files, instances without a crop, empty or duplicated candidate lists."""
    msgs = []
    for sname, rows in tables.items():
        root = roots[sname]
        if not Path(root).is_dir():
            msgs.append(f"{sname}: the crops root {root} is not a directory")
            continue
        missing = [p for r in rows for p in crop_paths(r, root) if not p.is_file()]
        if missing:
            msgs.append(f"{sname}: {len(missing)} crop file(s) missing under {root}, first {missing[0]}")
        for what, bad in (("instance(s) without a crop", [r for r in rows if not r["crops"]]),
                          ("instance(s) with an empty candidate list", [r for r in rows if not r["list10"] or not r["list30"]]),
                          ("instance(s) with a duplicated candidate (the enum of the schema must be unique)",
                           [r for r in rows if len(set(r["list10"])) != len(r["list10"]) or len(set(r["list30"])) != len(r["list30"])])):
            if bad:
                msgs.append(f"{sname}: {len(bad)} {what}, first {bad[0]['scene']}/{bad[0]['inst']}")
    return msgs


# ---------------------------------------------------------------- lists and files
def shown_lists(arm: str, rows: list[dict], x2: dict | None = None) -> tuple[dict, set]:
    """({ikey: candidate list shown to the model, None for the free arm}, the keys that cannot be called): N5 on an instance whose X2 call failed has no input."""
    src = K.ARMS[arm][1]
    lists, blocked = {}, set()
    for r in rows:
        k = K.ikey(r)
        if src is None:
            lists[k] = None
        elif src == "union_open":
            xr = (x2 or {})[k]
            if xr["status"] == "error":
                lists[k] = None
                blocked.add(k)
            else:
                lists[k] = K.union_list(list(r["list10"]), xr.get("names") or [])
        else:
            lists[k] = list(r[src])
    return lists, blocked


def read_x2(out: Path, sname: str, rows: list[dict]) -> dict:
    """{ikey: X2 record} of a set; N5 needs a record for every instance."""
    p = Path(out) / "X2" / f"{sname}.jsonl"
    if not p.is_file():
        raise Fatal(f"N5 needs the free names of X2: {p} does not exist (run X2 first)")
    recs = {K.ikey(x): x for x in K.read_jsonl(p)}
    lost = [r for r in rows if K.ikey(r) not in recs]
    if lost:
        raise Fatal(f"N5 needs the free names of X2 for every instance: {len(lost)} of {len(rows)} instances of set {sname} have no record in {p}, first {lost[0]['scene']}/{lost[0]['inst']}")
    return recs


def is_complete(path: Path, rows: list[dict], shown: dict) -> bool:
    """The output file is what this run would write: a record for every instance, none of status error, and (chooser arms) with the list this run shows."""
    p = Path(path)
    if not p.is_file():
        return False
    try:
        recs = {K.ikey(x): x for x in K.read_jsonl(p)}
        for r in rows:
            k = K.ikey(r)
            x = recs.get(k)
            if x is None or x["status"] == "error" or (shown[k] is not None and x["list"] != shown[k]):
                return False
    except (ValueError, KeyError, TypeError):
        return False
    return True


# ---------------------------------------------------------------- calls
def make_caller(model: str, log: Path, workers: int):
    """eval.name3d_run.Caller2 as eval.frozen_gpu.stage_a5_vlm builds it (no thinking, no extra body); a logged call that failed is dropped from the resume cache so that a re-run asks again."""
    if "OPENAI_BASE_URL" not in os.environ:
        raise Fatal("OPENAI_BASE_URL is not set (the vLLM server of the job)")
    Path(log).parent.mkdir(parents=True, exist_ok=True)
    cl = Caller2(model, False, Path(log), workers=workers)
    cache = getattr(cl, "cache", None)
    if isinstance(cache, dict):
        for key in [k for k, v in cache.items() if v.get("error")]:
            del cache[key]
    return cl


def to_record(r: dict, arm: str, kind: str, shown: list[str] | None, call: dict | None) -> dict:
    """The output record of one instance from its call record (None = not called: status error)."""
    if call is None or call.get("error"):
        return K.out_record(r, arm, "error", lst=shown)
    pt, ct = int(call.get("pt") or 0), int(call.get("ct") or 0)
    text = call.get("text") or ""
    if kind == "free":
        names = K.parse_free(text)
        return K.out_record(r, arm, "ok" if names else "bad", choice=names[0] if names else None, names=names, pt=pt, ct=ct)
    status, name = K.parse_choice(text, shown or [])
    return K.out_record(r, arm, status, choice=name, lst=shown, pt=pt, ct=ct)


def summary_line(arm: str, sname: str, recs: list[dict], seconds: float, skipped: bool = False) -> str:
    c = Counter(x["status"] for x in recs)
    ans = [x for x in recs if x["status"] != "error"]
    pt = sum(x["pt"] for x in ans) / len(ans) if ans else 0.0
    ct = sum(x["ct"] for x in ans) / len(ans) if ans else 0.0
    return (f"NAMER2_OPEN arm={arm} set={sname} instances={len(recs)} ok={c['ok']} none={c['none']} bad={c['bad']} error={c['error']} "
            f"pt_mean={pt:.1f} ct_mean={ct:.1f} seconds={seconds:.1f}" + (" skipped=1" if skipped else ""))


def run_arm_set(arm: str, sname: str, rows: list[dict], root: Path, out: Path, get_caller, x2: dict | None = None) -> tuple[list[dict], bool, float]:
    """One (arm, set): (records in table order, skipped because the file was complete, seconds)."""
    kind = K.ARMS[arm][0]
    path = Path(out) / arm / f"{sname}.jsonl"
    t0 = time.time()
    shown, blocked = shown_lists(arm, rows, x2)
    if is_complete(path, rows, shown):
        want = {K.ikey(r) for r in rows}                          # (a smoke test over a file of a full run: count only the instances of this run)
        return [x for x in K.read_jsonl(path) if K.ikey(x) in want], True, time.time() - t0
    tasks, keys = [], []
    for r in rows:
        k = K.ikey(r)
        if k in blocked or not r["crops"]:
            continue
        text, schema = K.instance_task(r, kind, shown[k])
        tasks.append(([str(p) for p in crop_paths(r, root)], text, schema))
        keys.append(k)
    calls = get_caller(arm).batch(f"{arm}/{sname}", tasks) if tasks else []
    by = dict(zip(keys, calls))
    recs = [to_record(r, arm, kind, shown[K.ikey(r)], by.get(K.ikey(r))) for r in rows]
    K.write_jsonl(path, recs)
    return recs, False, time.time() - t0


# ---------------------------------------------------------------- modes
def counts_line(out: Path, sets: list[str], arms: list[str]) -> str:
    parts = []
    for arm in arms:
        for sname in sets:
            p = Path(out) / arm / f"{sname}.jsonl"
            if not p.is_file():
                parts.append(f"{arm}/{sname}=missing")
                continue
            c = Counter(x["status"] for x in K.read_jsonl(p))
            parts.append(f"{arm}/{sname}={sum(c.values())}(ok={c['ok']},none={c['none']},bad={c['bad']},error={c['error']})")
    return " ".join(parts)


def run(a, sets: list[str], arms: list[str], tables: dict, roots: dict) -> int:
    out = Path(a.out)
    if "N5" in arms and "X2" not in arms:                       # fail before the first call, not after the other arms
        for sname in sets:
            read_x2(out, sname, tables[sname])
    callers: dict = {}

    def get_caller(arm):
        if arm not in callers:
            callers[arm] = make_caller(a.model, out / arm / "calls.jsonl", a.workers)
        return callers[arm]

    n_err = 0
    for arm in arms:
        for sname in sets:
            x2 = read_x2(out, sname, tables[sname]) if arm == "N5" else None
            recs, skipped, secs = run_arm_set(arm, sname, tables[sname], roots[sname], out, get_caller, x2)
            print(summary_line(arm, sname, recs, secs, skipped), flush=True)
            n_err += sum(1 for x in recs if x["status"] == "error")
    print(f"NAMER2_OPEN_DONE arms={','.join(arms)} sets={','.join(sets)} errors={n_err}", flush=True)
    return EXIT_ERRORS if n_err else 0


def _split(s: str) -> list[str]:
    return list(dict.fromkeys(x.strip() for x in (s or "").split(",") if x.strip()))


def _main(a, ap) -> int:
    sets = _split(a.sets)
    if not sets:
        ap.error("--sets is empty")
    want = _split(a.arms)
    bad = [x for x in want if x not in ORDER]
    if bad or not want:
        ap.error(f"--arms: {bad or 'empty'}; this tool runs {','.join(ORDER)} (the paid arms run on the local machine)")
    arms = [x for x in ORDER if x in want]
    if a.counts:
        if not a.out:
            ap.error("--counts needs --out")
        print(counts_line(a.out, sets, arms))
        return 0
    if not a.data or not a.crops_root:
        ap.error("--data and --crops-root are required")
    roots = parse_crops_root(a.crops_root)
    absent = [s for s in sets if s not in roots]
    if absent:
        raise Fatal(f"--crops-root has no entry for set(s) {absent}")
    tables = {s: load_table(a.data, s, a.limit) for s in sets}
    problems = table_problems(tables, roots)
    if a.check:
        for s in sets:
            print(f"NAMER2_OPEN_CHECK set={s} instances={len(tables[s])} crops={sum(len(r['crops'][:K.MAX_CROPS]) for r in tables[s])} root={roots[s]}")
        for m in problems:
            print("PROBLEM", m)
        print("NAMER2_OPEN_CHECK " + ("FAILED" if problems else "ok"), flush=True)
        return 2 if problems else 0
    if problems:
        raise Fatal("; ".join(problems))
    if not a.out or not a.model:
        ap.error("--out and --model are required")
    return run(a, sets, arms, tables, roots)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="MAIN/namer2 open arms (X2, N1, X1, N5) against a vLLM server; see the module docstring")
    ap.add_argument("--data", type=Path, help="DIR with <set>/instances.jsonl")
    ap.add_argument("--crops-root", default=None, help="val=PATH,dev=PATH,sealed=PATH: the directory the crop file names of each set are relative to")
    ap.add_argument("--out", type=Path, help="DIR: OUT/<arm>/<set>.jsonl and OUT/<arm>/calls.jsonl")
    ap.add_argument("--sets", default=",".join(K.SETS))
    ap.add_argument("--arms", default=",".join(ORDER))
    ap.add_argument("--model", default=None, help="the served model name (q32)")
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--limit", type=int, default=None, help="smoke test: the first N instances of each set")
    ap.add_argument("--check", action="store_true", help="pre-flight without a server")
    ap.add_argument("--counts", action="store_true", help="print the status counts of the written files and exit")
    a = ap.parse_args(argv)
    if a.workers < 1 or (a.limit is not None and a.limit < 1):
        ap.error("--workers and --limit must be positive")
    try:
        return _main(a, ap)
    except Fatal as e:
        print(f"namer2_open: {e}", file=sys.stderr, flush=True)
        return 2


if __name__ == "__main__":
    sys.exit(main())
