"""MF3D EASY-single, stage 2a: the result of the re-draw of the dead scenes, from three files only: the first-pass `lists/summary.json` (results/mf3d/capture/summary_first_pass.json), the `lists/summary.json`
written by the final job after the re-draw, and the category-level split (results/voldial/easy_split_v2.tsv); optionally the cluster's `state/render_times.tsv` (stage seconds per attempt) and a `sacct -P` table of
the re-draw jobs (elapsed time of the one-GPU array tasks).

    python -m tools.mf3_redraw_summary --before results/mf3d/capture/summary_first_pass.json --after results/mf3d/capture/summary_final.json --split results/voldial/easy_split_v2.tsv \
        [--render-times results/mf3d/capture/render_times_final.tsv] [--sacct results/mf3d/capture/sacct_redraw.tsv] --out results/mf3d/redraw

Outputs (OUT): redraw_result.tsv (one row per scene that was dead in the first pass), counts_by_category.tsv, counts.json (scenes and categories per split before and after, the check that the scenes finished in the
first pass are untouched, GPU time of the re-draw).  Exit 1 when a check fails (`problems` in counts.json).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ORIGINAL_ATTEMPTS = 2


def read_tsv(p) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, rows: list[dict], cols: list[str]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join("" if r.get(c) is None else str(r[c]) for c in cols) + "\n")


def split_counts(summary: dict, split_rows: list[dict]) -> dict:
    by = {r["scene_id"]: r for r in split_rows}
    out = {}
    for sp in ("DEV", "TEST"):
        planned = [r for r in split_rows if r["split"] == sp]
        done = [sid for sid, e in summary["scenes"].items() if e["status"] == "done" and sid in by and by[sid]["split"] == sp]
        listed = [sid for sid, e in summary["scenes"].items() if e.get("listed") and sid in by and by[sid]["split"] == sp]
        dead = [sid for sid, e in summary["scenes"].items() if e["status"] == "dead" and sid in by and by[sid]["split"] == sp]
        out[sp] = {"planned_scenes": len(planned), "planned_categories": len({r["category"] for r in planned}), "done_scenes": len(done), "listed_scenes": len(listed),
                   "categories_with_a_scene": len({by[s]["category"] for s in done}), "dead_scenes": sorted(dead),
                   "categories_without_a_scene": sorted({r["category"] for r in planned} - {by[s]["category"] for s in done})}
    return out


def render_seconds(rows: list[dict], sids: set[str]) -> dict:
    """Stage seconds recorded for the attempts of the re-draw (attempt number 2 or more) of the given scenes, by stage and by outcome of the attempt."""
    stages: Counter = Counter()
    per_attempt: dict = defaultdict(float)
    for r in rows:
        if r["sid"] in sids and int(r["attempt"]) >= ORIGINAL_ATTEMPTS:
            stages[r["stage"]] += float(r["secs"])
            per_attempt[(r["sid"], int(r["attempt"]))] += float(r["secs"])
    return {"n_attempts_run": len(per_attempt), "stage_seconds": dict(sorted(stages.items())), "total_stage_seconds": sum(stages.values()), "total_stage_hours": sum(stages.values()) / 3600.0,
            "seconds_per_attempt": {f"{s} a{k}": v for (s, k), v in sorted(per_attempt.items())}}


def sacct_hours(rows: list[dict]) -> dict:
    """GPU hours of the re-draw's array tasks from a `sacct -X -P` table (JobID, JobName, Elapsed, State, AllocTRES): one GPU per task, Elapsed [D-]HH:MM:SS."""
    def secs(x: str) -> float:
        d, _, t = x.partition("-") if "-" in x else ("0", "", x)
        h, m, s = (t or x).split(":")
        return int(d) * 86400 + int(h) * 3600 + int(m) * 60 + float(s)
    tasks = [r for r in rows if r.get("JobName") == "mf3_scene" and "_" in r.get("JobID", "") and "." not in r["JobID"]]
    gpu_s = 0.0
    for r in tasks:
        n = 1
        for part in (r.get("AllocTRES") or "").split(","):
            if part.startswith("gres/gpu="):
                n = int(part.split("=")[1])
        gpu_s += secs(r["Elapsed"]) * n
    return {"n_array_tasks": len(tasks), "gpu_hours": gpu_s / 3600.0, "states": dict(Counter(r["State"].split()[0] for r in tasks))}


def build(before, after, split_rows, out, render_rows=None, sacct_rows=None) -> dict:
    b, a = before["scenes"], after["scenes"]
    by = {r["scene_id"]: r for r in split_rows}
    problems: list[str] = []
    dead0 = sorted(s for s, e in b.items() if e["status"] == "dead")
    done0 = sorted(s for s, e in b.items() if e["status"] == "done")
    # the scenes finished in the first pass are untouched
    changed = [s for s in done0 if a[s]["status"] != "done" or a[s].get("attempt_used") != b[s].get("attempt_used") or a[s].get("seed_used") != b[s].get("seed_used")]
    for s in changed:
        problems.append(f"{s}: finished in the first pass but attempt / seed / status changed")
    rows = []
    for s in dead0:
        e = a[s]
        atts = e.get("attempts") or {}
        extra = {k: v for k, v in atts.items() if int(k) >= ORIGINAL_ATTEMPTS}
        used = e.get("attempt_used")
        if e["status"] == "done" and not e.get("redraw"):
            problems.append(f"{s}: done but the summary does not mark it as a re-draw")
        if e["status"] == "done" and (used is None or int(used) < ORIGINAL_ATTEMPTS):
            problems.append(f"{s}: done with attempt {used}, a re-draw has attempt 2 or later")
        rows.append({"sid": s, "category": by.get(s, {}).get("category"), "split_v2": by.get(s, {}).get("split"), "object": by.get(s, {}).get("object"), "first_pass_status": "dead",
                     "first_pass_seeds": ",".join(str((atts.get(str(k)) or {}).get("seed")) for k in range(ORIGINAL_ATTEMPTS)), "status_after": e["status"], "restored": int(e["status"] == "done"),
                     "attempt_used": used, "seed_used": e.get("seed_used"), "redraw_flag_in_summary": int(bool(e.get("redraw"))), "n_redraw_attempts": len(extra),
                     "redraw_attempts": " ".join(f"a{k}:seed{v.get('seed')}:{v.get('status')}" + (f"({','.join(sorted({g for gl in (v.get('failed_gates') or {}).values() for g in (gl or [])}))})" if v.get("status") == "failed" else "")
                                                 for k, v in sorted(extra.items(), key=lambda kv: int(kv[0]))), "gpu_host": e.get("gpu_host"), "gpu": e.get("gpu"), "option_changed": "none", "listed": int(bool(e.get("listed")))})
    redrawn = sorted(s for s, e in a.items() if e.get("redraw"))
    if redrawn != sorted(s for s in dead0 if a[s]["status"] == "done"):
        problems.append(f"summary redrawn_scenes {redrawn} differ from the restored scenes")
    if after.get("redrawn_scenes") is not None and sorted(after["redrawn_scenes"]) != redrawn:
        problems.append("summary redrawn_scenes list differs from the scenes marked redraw")
    if after.get("problems"):
        problems.append(f"the lists' own problems: {after['problems']}")
    cats = defaultdict(lambda: {"planned": 0, "done_before": 0, "done_after": 0, "restored": []})
    for r in split_rows:
        c = cats[r["category"]]
        c["split_v2"] = r["split"]
        c["planned"] += 1
        c["done_before"] += int(b[r["scene_id"]]["status"] == "done")
        c["done_after"] += int(a[r["scene_id"]]["status"] == "done")
        if b[r["scene_id"]]["status"] != "done" and a[r["scene_id"]]["status"] == "done":
            c["restored"].append(r["scene_id"])
    crow = [{"category": k, "split_v2": v["split_v2"], "planned": v["planned"], "done_before": v["done_before"], "done_after": v["done_after"], "restored": ",".join(v["restored"])} for k, v in sorted(cats.items())]
    res = {"before": {"counts": before["counts"], "by_split": split_counts(before, split_rows)}, "after": {"counts": after["counts"], "by_split": split_counts(after, split_rows)},
           "restored": sorted(s for s in dead0 if a[s]["status"] == "done"), "still_dead": sorted(s for s in dead0 if a[s]["status"] == "dead"), "not_finished": sorted(s for s in dead0 if a[s]["status"] not in ("done", "dead")),
           "redrawn_scenes": redrawn, "attempt_used_counts_before": before.get("attempt_used_counts"), "attempt_used_counts_after": after.get("attempt_used_counts"),
           "untouched": {"n_done_in_first_pass": len(done0), "n_changed": len(changed), "changed": changed}, "problems": problems,
           "seeds_used_by_restored": {s: a[s].get("seed_used") for s in dead0 if a[s]["status"] == "done"},
           "categories": {"n_categories": len(cats), "n_categories_with_a_scene_before": sum(1 for v in cats.values() if v["done_before"]), "n_categories_with_a_scene_after": sum(1 for v in cats.values() if v["done_after"])}}
    if render_rows is not None:
        res["render_seconds_redraw"] = render_seconds(render_rows, set(dead0))
    if sacct_rows is not None:
        res["sacct"] = sacct_hours(sacct_rows)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_tsv(out / "redraw_result.tsv", rows, ["sid", "category", "split_v2", "object", "first_pass_status", "first_pass_seeds", "status_after", "restored", "attempt_used", "seed_used", "redraw_flag_in_summary",
                                               "n_redraw_attempts", "redraw_attempts", "gpu_host", "gpu", "option_changed", "listed"])
    write_tsv(out / "counts_by_category.tsv", crow, ["category", "split_v2", "planned", "done_before", "done_after", "restored"])
    (out / "counts.json").write_text(json.dumps(res, indent=1) + "\n")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--render-times", default=None)
    ap.add_argument("--sacct", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    render = None
    if a.render_times:
        render = []
        for ln in Path(a.render_times).read_text().splitlines():
            f = ln.split("\t")
            if len(f) >= 7:
                render.append({"sid": f[0], "stage": f[1], "secs": f[2], "attempt": f[5]})
    sacct = None
    if a.sacct:
        with open(a.sacct, newline="") as f:
            sacct = list(csv.DictReader(f, delimiter="|"))
    r = build(json.load(open(a.before)), json.load(open(a.after)), read_tsv(a.split), a.out, render, sacct)
    print(f"restored {len(r['restored'])} of {len(r['restored']) + len(r['still_dead']) + len(r['not_finished'])} dead scenes (still dead {r['still_dead']}, not finished {r['not_finished']}); "
          f"after: {r['after']['counts']}; problems {len(r['problems'])}")
    for p in r["problems"]:
        print("PROBLEM:", p)
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
